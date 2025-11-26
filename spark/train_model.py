#!/usr/bin/env python3
"""
Music Recommendation System - Spark Training Job
Trains KMeans clustering model on Spotify audio features
"""

import os
import sys
from pyspark.sql import SparkSession
from pyspark.ml.feature import VectorAssembler, StandardScaler
from pyspark.ml.clustering import KMeans
from pyspark.ml import Pipeline

def main():
    print("=" * 80)
    print("MUSIC RECOMMENDATION SYSTEM - MODEL TRAINING")
    print("=" * 80)
    
    # Initialize Spark Session
    print("\n[1/6] Initializing Spark Session...")
    spark = SparkSession.builder \
        .appName("MusicRecommenderTraining") \
        .master("spark://spark-master:7077") \
        .config("spark.executor.memory", "2g") \
        .config("spark.driver.memory", "1g") \
        .config("spark.sql.adaptive.enabled", "true") \
        .getOrCreate()
    
    print(f"Spark Version: {spark.version}")
    print(f"Spark Master: {spark.sparkContext.master}")
    
    # Read data from HDFS
    print("\n[2/6] Reading data from HDFS...")
    hdfs_path = "hdfs://namenode:9000/data/spotify_data.csv"
    
    try:
        df = spark.read.csv(hdfs_path, header=True, inferSchema=True)
        print(f"Successfully loaded {df.count()} songs from HDFS")
    except Exception as e:
        print(f"Error reading from HDFS: {e}")
        print("Attempting to read from local file system...")
        df = spark.read.csv("/data/spotify_data.csv", header=True, inferSchema=True)
        print(f"Successfully loaded {df.count()} songs from local filesystem")
    
    # Show sample data
    print("\nSample data:")
    df.show(5, truncate=False)
    
    # Select audio features for clustering
    print("\n[3/6] Preparing features for clustering...")
    feature_columns = [
        'danceability', 'energy', 'loudness', 'speechiness',
        'acousticness', 'instrumentalness', 'liveness', 'valence', 'tempo'
    ]
    
    # Cast columns to double first (this may introduce nulls for non-numeric values)
    from pyspark.sql.types import DoubleType
    df_casted = df
    for col_name in feature_columns:
        df_casted = df_casted.withColumn(col_name, df_casted[col_name].cast(DoubleType()))
    
    # Remove rows with null values in feature columns (including those created by casting)
    df_clean = df_casted.dropna(subset=feature_columns)
        
    print(f"Cleaned dataset: {df_clean.count()} songs")
    print(f"Removed {df.count() - df_clean.count()} songs with missing values or invalid formats")
    
    # Print schema to verify
    df_clean.printSchema()
    
    # Create feature vector
    assembler = VectorAssembler(
        inputCols=feature_columns,
        outputCol="features_raw"
    )
    
    # Normalize features
    scaler = StandardScaler(
        inputCol="features_raw",
        outputCol="features",
        withStd=True,
        withMean=True
    )
    
    # Train KMeans clustering model
    print("\n[4/6] Training KMeans clustering model...")
    print("Using 50 clusters for optimal grouping of 114K songs")
    
    kmeans = KMeans(
        k=50,
        seed=42,
        maxIter=20,
        featuresCol="features",
        predictionCol="cluster"
    )
    
    # Create pipeline
    pipeline = Pipeline(stages=[assembler, scaler, kmeans])
    
    # Train model
    print("Training in progress...")
    model = pipeline.fit(df_clean)
    
    print("Training completed!")
    
    # Evaluate model
    print("\n[5/6] Evaluating model...")
    predictions = model.transform(df_clean)
    
    # Show cluster distribution
    print("\nCluster distribution:")
    cluster_dist = predictions.groupBy("cluster").count().orderBy("cluster")
    cluster_dist.show(50)
    
    # Calculate Within Set Sum of Squared Errors
    kmeans_model = model.stages[-1]
    wssse = kmeans_model.summary.trainingCost
    print(f"\nWithin Set Sum of Squared Errors (WSSSE): {wssse:.2f}")
    
    # Save model to HDFS
    print("\n[6/6] Saving model to HDFS...")
    model_path = "hdfs://namenode:9000/models/music_recommender"
    
    try:
        model.write().overwrite().save(model_path)
        print(f"Model successfully saved to {model_path}")
    except Exception as e:
        print(f"Error saving to HDFS: {e}")
        print("Attempting to save to local filesystem...")
        local_model_path = "/opt/spark-apps/models/music_recommender"
        os.makedirs("/opt/spark-apps/models", exist_ok=True)
        model.write().overwrite().save(local_model_path)
        print(f"Model saved to local filesystem: {local_model_path}")
    
    # Save predictions with track info for Flask app
    print("\nSaving predictions for recommendation engine...")
    predictions_df = predictions.select(
        "track_id", "track_name", "artists", "album_name",
        "popularity", "duration_ms", "cluster",
        *feature_columns
    )
    
    predictions_path = "hdfs://namenode:9000/data/predictions.parquet"
    try:
        predictions_df.write.mode("overwrite").parquet(predictions_path)
        print(f"Predictions saved to {predictions_path}")
    except Exception as e:
        print(f"Error saving predictions: {e}")
        local_predictions_path = "/opt/spark-apps/predictions.parquet"
        predictions_df.write.mode("overwrite").parquet(local_predictions_path)
        print(f"Predictions saved locally: {local_predictions_path}")
    
    print("\n" + "=" * 80)
    print("MODEL TRAINING COMPLETED SUCCESSFULLY!")
    print("=" * 80)
    print(f"\nModel Statistics:")
    print(f"  - Total songs processed: {df_clean.count()}")
    print(f"  - Number of clusters: 50")
    print(f"  - Features used: {len(feature_columns)}")
    print(f"  - WSSSE: {wssse:.2f}")
    print("\nNext steps:")
    print("  1. Start the Flask application")
    print("  2. Access the web UI at http://localhost:5000")
    print("=" * 80)
    
    spark.stop()

if __name__ == "__main__":
    main()
