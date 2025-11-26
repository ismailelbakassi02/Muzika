from pyspark.sql import SparkSession
from pyspark.ml.feature import VectorAssembler, StandardScaler
from pyspark.sql.functions import col, udf
from pyspark.sql.types import FloatType
import numpy as np

class MusicRecommender:
    def __init__(self):
        self.spark = SparkSession.builder \
            .appName("MusicRecommendation") \
            .master("spark://spark-master:7077") \
            .config("spark.executor.memory", "2g") \
            .getOrCreate()
        
        self.df = None
        self.features_df = None
        self.feature_vectors = None
        
    def load_data_from_hdfs(self, hdfs_path="hdfs://namenode:9000/data/spotify_data.csv"):
        """Load CSV from HDFS"""
        print("Loading data from HDFS...")
        self.df = self.spark.read.csv(hdfs_path, header=True, inferSchema=True)
        print(f"Loaded {self.df.count()} songs from HDFS")
        return self.df
    
    def prepare_features(self):
        """Extract and normalize audio features for similarity calculation"""
        print("Preparing features...")
        
        # Select audio features
        feature_cols = [
            'danceability', 'energy', 'loudness', 'speechiness',
            'acousticness', 'instrumentalness', 'liveness', 'valence', 'tempo'
        ]
        
        # Remove rows with null values
        self.df = self.df.dropna(subset=feature_cols + ['track_name', 'artists', 'track_id'])
        
        # Assemble features into vector
        assembler = VectorAssembler(inputCols=feature_cols, outputCol="raw_features")
        df_assembled = assembler.transform(self.df)
        
        # Normalize features (important for similarity calculation)
        scaler = StandardScaler(inputCol="raw_features", outputCol="features")
        scaler_model = scaler.fit(df_assembled)
        self.features_df = scaler_model.transform(df_assembled)
        
        print("Features prepared and normalized")
        return self.features_df
    
    def calculate_similarity(self, song_name, top_n=10):
        """Calculate cosine similarity between input song and all others"""
        print(f"🎵 Finding songs similar to: {song_name}")
        
        # Find the input song
        input_song = self.features_df.filter(
            col("track_name").contains(song_name)
        ).first()
        
        if not input_song:
            print(f" Song '{song_name}' not found")
            return []
        
        # Get the input song's feature vector
        input_vector = np.array(input_song['features'])
        
        # Calculate cosine similarity with all songs
        def cosine_similarity(features):
            if features is None:
                return 0.0
            other_vector = np.array(features)
            dot_product = np.dot(input_vector, other_vector)
            norm_product = np.linalg.norm(input_vector) * np.linalg.norm(other_vector)
            if norm_product == 0:
                return 0.0
            return float(dot_product / norm_product)
        
        similarity_udf = udf(cosine_similarity, FloatType())
        
        # Add similarity score to all songs
        df_with_similarity = self.features_df.withColumn(
            "similarity", 
            similarity_udf(col("features"))
        )
        
        # Get top N most similar songs (excluding the input song itself)
        recommendations = df_with_similarity.filter(
            col("track_name") != input_song['track_name']
        ).orderBy(col("similarity").desc()).limit(top_n)
        
        # Convert to list of dictionaries
        results = []
        for row in recommendations.collect():
            results.append({
                'track_id': row['track_id'],
                'track_name': row['track_name'],
                'artists': row['artists'],
                'duration_ms': row['duration_ms'],
                'similarity': float(row['similarity']),
                'danceability': float(row['danceability']),
                'energy': float(row['energy'])
            })
        
        print(f" Found {len(results)} similar songs")
        return results
    
    def search_songs(self, query):
        """Search songs by name prefix (for autocomplete)"""
        matching_songs = self.df.filter(
            col("track_name").contains(query)
        ).select("track_name", "artists", "track_id").limit(10)
        
        results = []
        for row in matching_songs.collect():
            results.append({
                'track_id': row['track_id'],
                'track_name': row['track_name'],
                'artists': row['artists']
            })
        return results
    
    def get_all_song_names(self):
        """Get all unique song names for autocomplete"""
        songs = self.df.select("track_name", "artists").distinct().limit(1000).collect()
        return [{'track_name': row['track_name'], 'artists': row['artists']} for row in songs]
    
    def stop(self):
        """Stop Spark session"""
        self.spark.stop()

# Main execution
if __name__ == "__main__":
    recommender = MusicRecommender()
    
    # Load data from HDFS
    recommender.load_data_from_hdfs()
    
    # Prepare features
    recommender.prepare_features()
    
    # Test recommendation
    test_song = "Love"
    recommendations = recommender.calculate_similarity(test_song)
    
    print("\n Recommendations:")
    for i, song in enumerate(recommendations, 1):
        print(f"{i}. {song['track_name']} by {song['artists']} (similarity: {song['similarity']:.2f})")