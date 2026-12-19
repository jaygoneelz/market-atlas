import os

from pyspark.sql import SparkSession


def get_spark(app: str = "market-atlas") -> SparkSession:
    os.environ.setdefault("PYSPARK_PYTHON", "python3")
    spark = (
        SparkSession.builder.appName(app)
        .master(os.environ.get("ATLAS_SPARK_MASTER", "local[*]"))
        .config("spark.sql.shuffle.partitions", os.environ.get("ATLAS_SHUFFLE_PARTITIONS", "8"))
        .config("spark.driver.memory", os.environ.get("ATLAS_DRIVER_MEMORY", "3g"))
        .config("spark.sql.session.timeZone", "UTC")
        .config("spark.ui.enabled", "false")
        .config("spark.ui.showConsoleProgress", "false")
        .getOrCreate()
    )
    spark.sparkContext.setLogLevel("ERROR")
    return spark
