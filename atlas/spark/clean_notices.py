import argparse

from pyspark.sql import DataFrame, Window
from pyspark.sql import functions as F
from pyspark.sql import types as T

from atlas.spark.session import get_spark
from atlas.spark.udfs import itl1_from_region, normalise_name, postcode_from_address

S, D, A = T.StringType(), T.DoubleType(), T.ArrayType

ident = T.StructType([T.StructField("scheme", S), T.StructField("id", S)])
address = T.StructType([T.StructField(n, S) for n in ("streetAddress", "locality", "region", "postalCode", "countryName")])
value = T.StructType([T.StructField("amount", D), T.StructField("amountGross", D), T.StructField("currency", S)])
classification = T.StructType([T.StructField("scheme", S), T.StructField("id", S), T.StructField("description", S)])

RELEASE_SCHEMA = T.StructType([
    T.StructField("ocid", S),
    T.StructField("id", S),
    T.StructField("date", S),
    T.StructField("tag", A(S)),
    T.StructField("_source", S),
    T.StructField("buyer", T.StructType([T.StructField("id", S), T.StructField("name", S)])),
    T.StructField("parties", A(T.StructType([
        T.StructField("id", S), T.StructField("name", S), T.StructField("roles", A(S)),
        T.StructField("identifier", ident), T.StructField("additionalIdentifiers", A(ident)),
        T.StructField("address", address),
        T.StructField("details", T.StructType([T.StructField("scale", S)])),
    ]))),
    T.StructField("tender", T.StructType([
        T.StructField("id", S), T.StructField("title", S), T.StructField("description", S),
        T.StructField("status", S), T.StructField("value", value),
        T.StructField("classification", classification),
        T.StructField("legalBasis", T.StructType([T.StructField("id", S)])),
        T.StructField("tenderPeriod", T.StructType([T.StructField("endDate", S)])),
        T.StructField("items", A(T.StructType([
            T.StructField("classification", classification),
            T.StructField("additionalClassifications", A(classification)),
            T.StructField("deliveryAddresses", A(address)),
        ]))),
    ])),
    T.StructField("awards", A(T.StructType([
        T.StructField("id", S), T.StructField("status", S), T.StructField("date", S),
        T.StructField("value", value),
        T.StructField("suppliers", A(T.StructType([T.StructField("id", S), T.StructField("name", S)]))),
    ]))),
    T.StructField("contracts", A(T.StructType([
        T.StructField("id", S), T.StructField("awardID", S), T.StructField("dateSigned", S), T.StructField("value", value),
    ]))),
])


def read_releases(spark, path: str) -> DataFrame:
    # weekly fetch windows overlap on updated notices, so the same release can arrive twice
    return spark.read.schema(RELEASE_SCHEMA).json(path).dropDuplicates(["ocid", "id"])


def notice_url(source, ocid, release_id):
    """Human-readable notice pages (checked in a browser): Find a Tender groups every notice for a procurement under
    /procurement/{ocid}; a Contracts Finder notice lives at /Notice/{guid}, its release id minus the numeric suffix."""
    cf_guid = F.regexp_extract(release_id, r"^([0-9a-fA-F-]{36})", 1)
    return (F.when(source == "fts", F.concat(F.lit("https://www.find-tender.service.gov.uk/procurement/"), ocid))
            .when(cf_guid != "", F.concat(F.lit("https://www.contractsfinder.service.gov.uk/Notice/"), cf_guid)))


def stage_of(tags):
    return (F.when(F.array_contains(tags, "award") | F.array_contains(tags, "awardUpdate")
                   | F.array_contains(tags, "contract"), "award")
            .when(F.array_contains(tags, "tender") | F.array_contains(tags, "tenderUpdate")
                  | F.array_contains(tags, "tenderAmendment"), "tender")
            .otherwise("planning"))


def regime_of(legal_basis, source):
    return (F.when(legal_basis == "2023/54", "procurement_act_2023")
            .when(legal_basis.startswith("3201"), "pcr_2015")
            .when(source == "cf", "contracts_finder")
            .otherwise("other"))


def build_projects(releases: DataFrame) -> DataFrame:
    r = releases.withColumn("release_ts", F.to_timestamp("date"))
    # flatten() returns NULL if any inner array is NULL, so every inner array is coalesced to empty first
    items = F.coalesce(F.col("tender.items"), F.array())
    empty = F.array().cast("array<string>")
    nested = lambda f: F.flatten(F.transform(items, lambda i: F.coalesce(f(i), empty)))
    cpvs = F.array_distinct(F.filter(F.concat(
        F.array(F.col("tender.classification.id")),
        F.transform(items, lambda i: i["classification"]["id"]),
        nested(lambda i: F.transform(i["additionalClassifications"], lambda c: c["id"])),
    ), lambda c: c.isNotNull()))
    regions = nested(lambda i: F.transform(i["deliveryAddresses"], lambda a: a["region"]))
    delivery_pc = nested(lambda i: F.transform(i["deliveryAddresses"], lambda a: a["postalCode"]))
    buyer = F.try_element_at(F.filter("parties", lambda p: F.array_contains(p["roles"], "buyer")), F.lit(1))

    per_release = r.select(
        "ocid", "_source", "release_ts", F.col("id").alias("release_id"),
        stage_of(F.col("tag")).alias("stage"),
        F.col("tender.title").alias("title"),
        F.col("tender.description").alias("description"),
        F.col("tender.status").alias("tender_status"),
        F.coalesce("tender.value.amount", "tender.value.amountGross").alias("tender_value"),
        F.col("tender.value.currency").alias("currency"),
        cpvs.alias("cpv_codes"),
        regime_of(F.col("tender.legalBasis.id"), F.col("_source")).alias("regime"),
        F.to_timestamp("tender.tenderPeriod.endDate").alias("tender_deadline"),
        F.coalesce(buyer["name"], F.col("buyer.name")).alias("buyer_name"),
        F.coalesce(buyer["identifier"]["scheme"], F.lit(None)).alias("buyer_id_scheme"),
        buyer["identifier"]["id"].alias("buyer_id"),
        buyer["address"]["postalCode"].alias("buyer_postcode_raw"),
        F.array_compact(regions).alias("delivery_regions"),
        F.array_compact(delivery_pc).alias("delivery_postcodes"),
        F.aggregate(F.coalesce("contracts", F.array()), F.lit(0.0),
                    lambda acc, c: acc + F.coalesce(c["value"]["amount"], c["value"]["amountGross"], F.lit(0.0))).alias("contract_value"),
        F.aggregate(F.coalesce("awards", F.array()), F.lit(0.0),
                    lambda acc, a: acc + F.coalesce(a["value"]["amount"], a["value"]["amountGross"], F.lit(0.0))).alias("award_value"),
    )

    empty = F.array().cast("array<string>")
    stage_rank = F.when(F.col("stage") == "award", 3).when(F.col("stage") == "tender", 2).otherwise(1)
    w_latest = Window.partitionBy("ocid").orderBy(F.col("release_ts").desc())
    latest = (per_release.withColumn("rn", F.row_number().over(w_latest)).filter("rn = 1").drop("rn"))
    rollup = per_release.groupBy("ocid").agg(
        F.min("release_ts").alias("first_seen"),
        F.max("release_ts").alias("last_updated"),
        F.max(stage_rank).alias("stage_rank"),
        F.max(F.when(F.col("tender_value") > 0, F.col("tender_value"))).alias("tender_value_any"),
        F.max(F.greatest("contract_value", "award_value")).alias("awarded_value"),
        F.array_distinct(F.flatten(F.collect_list(F.coalesce("cpv_codes", empty)))).alias("cpv_all"),
        F.array_distinct(F.flatten(F.collect_list(F.coalesce("delivery_regions", empty)))).alias("regions_all"),
        F.count("*").alias("release_count"),
    )
    p = latest.join(rollup, "ocid")
    region_itl1 = F.array_distinct(F.array_compact(F.transform("regions_all", lambda x: itl1_from_region(x))))
    return p.select(
        "ocid", F.col("_source").alias("source"), "title", "description", "regime",
        F.when(F.col("stage_rank") == 3, "award").when(F.col("stage_rank") == 2, "tender").otherwise("planning").alias("stage"),
        "tender_status",
        F.col("cpv_all").alias("cpv_codes"),
        F.try_element_at(F.col("cpv_all"), F.lit(1)).alias("cpv_main"),
        F.when(F.col("currency").isNull() | (F.col("currency") == "GBP"), F.col("tender_value_any")).alias("tender_value_gbp"),
        F.when(F.col("awarded_value") > 0, F.col("awarded_value")).alias("awarded_value_gbp"),
        "buyer_name", normalise_name("buyer_name").alias("buyer_name_norm"), "buyer_id_scheme", "buyer_id",
        postcode_from_address(F.col("buyer_postcode_raw")).alias("buyer_postcode"),
        region_itl1.alias("delivery_itl1"),
        postcode_from_address(F.try_element_at(F.col("delivery_postcodes"), F.lit(1))).alias("delivery_postcode"),
        "tender_deadline", "first_seen", "last_updated", "release_count",
        notice_url(F.col("_source"), F.col("ocid"), F.col("release_id")).alias("notice_url"),
    )


def build_award_suppliers(releases: DataFrame) -> DataFrame:
    """One row per (ocid, award, supplier). Supplier details come from the parties list; contact points are never read."""
    parties = releases.select("ocid", F.explode("parties").alias("p")).filter(F.array_contains("p.roles", "supplier"))
    coh = F.filter(F.concat(F.array("p.identifier"), F.coalesce("p.additionalIdentifiers", F.array())),
                   lambda i: i["scheme"] == "GB-COH")
    party_rows = parties.select(
        "ocid", F.col("p.id").alias("party_id"), F.col("p.name").alias("party_name"),
        F.try_element_at(coh, F.lit(1))["id"].alias("coh_number_raw"),
        F.col("p.address.streetAddress").alias("street"),
        F.col("p.address.postalCode").alias("postcode_raw"),
        F.col("p.address.region").alias("region_raw"),
        F.col("p.details.scale").alias("scale"),
    ).dropDuplicates(["ocid", "party_id"])

    awards = (releases.select("ocid", "_source", F.to_timestamp("date").alias("release_ts"), F.explode("awards").alias("a"))
              .select("ocid", "_source", "release_ts", F.col("a.id").alias("award_id"), F.col("a.status").alias("award_status"),
                      F.to_timestamp("a.date").alias("award_date"),
                      F.coalesce("a.value.amount", "a.value.amountGross").alias("award_value"),
                      F.explode_outer("a.suppliers").alias("s"))
              .select("ocid", "_source", "release_ts", "award_id", "award_status", "award_date", "award_value",
                      F.col("s.id").alias("party_id"), F.col("s.name").alias("supplier_name_in_award")))
    key = ["ocid", "award_id", "party_id"]
    first_pub = awards.groupBy(key).agg(F.min("release_ts").alias("award_published"))
    w = Window.partitionBy(*key).orderBy(F.col("release_ts").desc_nulls_last())
    awards = awards.withColumn("rn", F.row_number().over(w)).filter("rn = 1").drop("rn", "release_ts").join(first_pub, key)

    j = awards.join(party_rows, ["ocid", "party_id"], "left")
    name = F.coalesce("party_name", "supplier_name_in_award")
    return j.select(
        "ocid", F.col("_source").alias("source"), "award_id", "award_status", "award_date", "award_published", "award_value",
        "party_id", name.alias("supplier_name"), normalise_name(name).alias("supplier_name_norm"),
        F.upper(F.regexp_replace("coh_number_raw", r"[^0-9A-Za-z]", "")).alias("coh_number_raw"),
        F.coalesce(postcode_from_address(F.col("postcode_raw")), postcode_from_address(F.col("street"))).alias("supplier_postcode"),
        itl1_from_region(F.col("region_raw")).alias("supplier_itl1_reported"),
        "scale",
    ).filter(F.col("supplier_name").isNotNull())


def main(argv=None):
    p = argparse.ArgumentParser(description="Clean raw OCDS releases into projects and award suppliers")
    p.add_argument("--notices", default="data/raw/notices/*.jsonl.gz")
    p.add_argument("--out", default="data/work")
    args = p.parse_args(argv)
    spark = get_spark("clean-notices")
    releases = read_releases(spark, args.notices).cache()
    projects = build_projects(releases)
    suppliers = build_award_suppliers(releases)
    projects.write.mode("overwrite").parquet(f"{args.out}/projects")
    suppliers.write.mode("overwrite").parquet(f"{args.out}/award_suppliers")
    print(f"releases={releases.count()} projects={projects.count()} award_suppliers={suppliers.count()}")
    spark.stop()


if __name__ == "__main__":
    main()
