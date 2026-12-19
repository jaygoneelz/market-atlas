"""Entity resolution: link records with a company name (and maybe a postcode) to Companies House."""
import argparse

import pandas as pd
from pyspark.sql import DataFrame, Window
from pyspark.sql import functions as F
from pyspark.sql import types as T

from atlas.matching import score
from atlas.spark.session import get_spark
from atlas.spark.udfs import block_token, normalise_name, postcode_from_address

MAX_CANDIDATES_PER_KEY = 400
# formation agents and virtual offices register thousands of companies at one postcode
MAX_COMPANIES_PER_POSTCODE = 200


def prepare_companies(companies: DataFrame) -> DataFrame:
    c = companies.select(
        "company_number", F.col("name").alias("c_name"), F.col("postcode").alias("c_postcode"), F.col("status").alias("c_status"),
    ).withColumn("c_norm", normalise_name("c_name"))
    return (c.withColumn("c_token", block_token("c_norm"))
             .withColumn("c_district", F.split("c_postcode", " ")[0])
             .withColumn("c_area", F.regexp_extract("c_postcode", r"^([A-Z]+)", 1))
             .withColumn("c_prefix", F.substring("c_token", 1, 5)))


def prepare_left(df: DataFrame, id_col: str, name_col: str, postcode_col: str | None) -> DataFrame:
    pc = postcode_from_address(F.col(postcode_col)) if postcode_col else F.lit(None).cast("string")
    l = df.select(F.col(id_col).alias("l_id"), F.col(name_col).alias("l_name"), pc.alias("l_postcode"))
    l = l.withColumn("l_norm", normalise_name("l_name"))
    return (l.withColumn("l_token", block_token("l_norm"))
             .withColumn("l_district", F.split("l_postcode", " ")[0])
             .withColumn("l_area", F.regexp_extract("l_postcode", r"^([A-Z]+)", 1))
             .withColumn("l_prefix", F.substring("l_token", 1, 5)))


def candidates(left: DataFrame, comp: DataFrame) -> DataFrame:
    """Union of blocking passes. Common tokens are capped so one 'smith' doesn't pull in thousands of companies."""
    token_sizes = comp.groupBy("c_token").count().filter(F.col("count") <= MAX_CANDIDATES_PER_KEY * 25)
    comp_ok = comp.join(token_sizes.select("c_token"), "c_token")
    by_district = left.join(comp_ok, (left.l_token == comp_ok.c_token) & (left.l_district == comp_ok.c_district))
    by_area = left.join(comp_ok, (left.l_token == comp_ok.c_token) & (left.l_area == comp_ok.c_area) & (left.l_area != ""))
    by_exact_name = left.join(comp, left.l_norm == comp.c_norm)
    # same registered postcode catches spelling differences in the first word ("Marshdales" vs "Marshdale")
    busy = comp.groupBy("c_postcode").count().filter(F.col("count") > MAX_COMPANIES_PER_POSTCODE).select("c_postcode")
    comp_pc = comp.join(busy, "c_postcode", "left_anti")
    by_postcode = left.filter(F.col("l_postcode").isNotNull()).join(comp_pc, F.col("l_postcode") == F.col("c_postcode"))
    by_prefix_area = left.join(comp_ok, (left.l_prefix == comp_ok.c_prefix) & (left.l_area == comp_ok.c_area) & (left.l_area != ""))
    no_pc = left.filter(F.col("l_postcode").isNull()).join(comp_ok, F.col("l_token") == F.col("c_token"))
    prefix_ok = comp_ok.groupBy("c_prefix").count().filter(F.col("count") <= MAX_CANDIDATES_PER_KEY * 25).select("c_prefix")
    comp_prefix = comp_ok.join(prefix_ok, "c_prefix")
    no_pc_prefix = left.filter(F.col("l_postcode").isNull()).join(comp_prefix, F.col("l_prefix") == F.col("c_prefix"))
    cols = ["l_id", "l_name", "l_norm", "l_postcode", "company_number", "c_name", "c_norm", "c_postcode", "c_status"]
    return (by_district.select(cols).unionByName(by_area.select(cols)).unionByName(by_exact_name.select(cols))
            .unionByName(by_postcode.select(cols)).unionByName(by_prefix_area.select(cols))
            .unionByName(no_pc.select(cols)).unionByName(no_pc_prefix.select(cols)).dropDuplicates(["l_id", "company_number"]))


SCORED = T.StructType([
    T.StructField("l_id", T.StringType()), T.StructField("company_number", T.StringType()),
    T.StructField("name_similarity", T.DoubleType()), T.StructField("postcode_score", T.DoubleType()),
    T.StructField("confidence", T.DoubleType()),
])


def _score_batches(batches):
    for pdf in batches:
        ns = [score.name_similarity(a, b) for a, b in zip(pdf.l_norm, pdf.c_norm)]
        ps = [score.postcode_score(a, b) for a, b in zip(pdf.l_postcode, pdf.c_postcode)]
        conf = [score.confidence(a, b, c, d) for a, b, c, d in zip(pdf.l_norm, pdf.c_norm, pdf.l_postcode, pdf.c_postcode)]
        # dissolved companies are still candidates but rank below an active one with the same score
        conf = [c - (0.01 if st != "Active" else 0.0) for c, st in zip(conf, pdf.c_status)]
        yield pd.DataFrame({"l_id": pdf.l_id, "company_number": pdf.company_number, "name_similarity": ns,
                            "postcode_score": ps, "confidence": conf})


def resolve(left: DataFrame, comp: DataFrame) -> DataFrame:
    pairs = candidates(left, comp)
    scored = pairs.select("l_id", "l_norm", "l_postcode", "company_number", "c_norm", "c_postcode", "c_status") \
                  .mapInPandas(_score_batches, SCORED)
    w = Window.partitionBy("l_id").orderBy(F.col("confidence").desc(), F.col("company_number"))
    ranked = scored.withColumn("rank", F.row_number().over(w))
    best = ranked.filter("rank = 1").drop("rank")
    second = ranked.filter("rank = 2").select("l_id", F.col("confidence").alias("second_confidence"))
    out = left.select("l_id", "l_name", "l_postcode").join(best, "l_id", "left").join(second, "l_id", "left")
    ambiguous = (F.col("second_confidence").isNotNull()
                 & (F.col("confidence") - F.col("second_confidence") < score.AMBIGUITY_MARGIN))
    band = (F.when(F.col("confidence").isNull() | (F.col("confidence") < score.REVIEW), "no_match")
            .when((F.col("confidence") >= score.AUTO_LINK) & ~ambiguous, "auto")
            .otherwise("review"))
    return out.withColumn("ambiguous", F.coalesce(ambiguous, F.lit(False))).withColumn("band", band) \
              .withColumn("company_number", F.when(F.col("band") == "no_match", None).otherwise(F.col("company_number")))


def resolve_suppliers(spark, suppliers_path: str, companies_path: str, use_ids: bool = True) -> DataFrame:
    """Award suppliers: an explicit Companies House number wins; everything else goes through name matching."""
    from atlas.ingest.companies_house import normalise_company_number
    norm_num = F.udf(lambda v: normalise_company_number(v) if v else None, T.StringType())
    s = spark.read.parquet(suppliers_path).withColumn("supplier_key", F.concat_ws("|", "ocid", "award_id", "party_id"))
    s = s.withColumn("coh_number", norm_num("coh_number_raw"))
    comp = prepare_companies(spark.read.parquet(companies_path)).cache()
    left = prepare_left(s, "supplier_key", "supplier_name", "supplier_postcode")
    matched = resolve(left, comp).withColumnRenamed("l_id", "supplier_key")
    j = s.join(matched.drop("l_name", "l_postcode"), "supplier_key", "left")
    known = comp.select(F.col("company_number").alias("coh_number"), F.lit(True).alias("coh_in_register"))
    j = j.join(known, "coh_number", "left")
    if use_ids:
        has_id = F.col("coh_in_register") == True  # noqa: E712
        j = (j.withColumn("match_method", F.when(has_id, "companies_house_id").otherwise(F.when(F.col("band") != "no_match", "name_postcode")))
              .withColumn("company_number", F.when(has_id, F.col("coh_number")).otherwise(F.col("company_number")))
              .withColumn("confidence", F.when(has_id, F.lit(1.0)).otherwise(F.col("confidence")))
              .withColumn("band", F.when(has_id, "auto").otherwise(F.col("band"))))
    return j


def main(argv=None):
    p = argparse.ArgumentParser(description="Resolve award suppliers and CRM accounts to Companies House")
    p.add_argument("--work", default="data/work")
    p.add_argument("--companies", default="data/full/companies.parquet")
    p.add_argument("--what", choices=["suppliers", "crm", "both"], default="both")
    args = p.parse_args(argv)
    spark = get_spark("resolve")
    if args.what in ("suppliers", "both"):
        out = resolve_suppliers(spark, f"{args.work}/award_suppliers", args.companies)
        out.write.mode("overwrite").parquet(f"{args.work}/supplier_matches")
        # evaluation run: hide the ids and see whether name matching finds the same company
        blind = resolve_suppliers(spark, f"{args.work}/award_suppliers", args.companies, use_ids=False)
        blind.filter(F.col("coh_in_register") == True).select(  # noqa: E712
            "supplier_key", "supplier_name", "supplier_postcode", "coh_number",
            F.col("company_number").alias("predicted"), "confidence", "band", "ambiguous",
        ).write.mode("overwrite").parquet(f"{args.work}/supplier_match_eval")
    if args.what in ("crm", "both"):
        comp = prepare_companies(spark.read.parquet(args.companies)).cache()
        crm = spark.read.parquet(f"{args.work}/crm/crm_accounts.parquet")
        left = prepare_left(crm, "crm_account_id", "account_name", "postcode")
        resolve(left, comp).withColumnRenamed("l_id", "crm_account_id").write.mode("overwrite").parquet(f"{args.work}/crm_matches")
    spark.stop()


if __name__ == "__main__":
    main()
