from pyspark.sql import SparkSession
from pyspark.ml.feature import VectorAssembler
import sys

print("Python version:", sys.version)

try:
    spark = SparkSession.builder.appName("Test").getOrCreate()
    print("Spark Session Created Successfully")
    va = VectorAssembler(inputCols=["a"], outputCol="b")
    print("VectorAssembler created")
    spark.stop()
except Exception as e:
    print("Error:", e)
