import pandas as pd
from pyspark.sql import functions as F
from pyspark.sql import types as T

from atlas.geo import NAME_TO_ITL1, normalise_postcode, postcode_in_text
from atlas.matching.normalise import block_token as _block_token
from atlas.matching.normalise import normalise_name as _normalise_name


@F.pandas_udf(T.StringType())
def normalise_name(s: pd.Series) -> pd.Series:
    return s.map(lambda v: _normalise_name(v) if isinstance(v, str) else None)


@F.pandas_udf(T.StringType())
def block_token(s: pd.Series) -> pd.Series:
    return s.map(lambda v: _block_token(v) if isinstance(v, str) else None)


@F.pandas_udf(T.StringType())
def postcode_from_address(s: pd.Series) -> pd.Series:
    return s.map(lambda v: (normalise_postcode(v) or postcode_in_text(v)) if isinstance(v, str) else None)


def itl1_from_region(col):
    """Native column expression (usable inside higher-order functions, unlike a Python UDF)."""
    code = F.upper(F.trim(col))
    by_name = F.create_map(*[F.lit(x) for kv in NAME_TO_ITL1.items() for x in kv])
    return (F.when(code.rlike("^(UK|TL)[C-N]"), F.concat(F.lit("TL"), F.substring(code, 3, 1)))
            .otherwise(by_name[F.lower(F.trim(col))]))
