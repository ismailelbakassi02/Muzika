"""
Music Recommendation Engine
Uses cosine similarity on normalized audio features to find similar songs
Returns maximum 20 songs with 80% similarity or above
"""

import pandas as pd
import numpy as np
from pyspark.sql import SparkSession
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.preprocessing import StandardScaler

class MusicRecommender:
    def __init__(self):
        """Initialize the Music Recommender with Spark session"""
        print("Initializing Spark Session for Recommender...")
        
        self.spark = SparkSession.builder \
            .appName("MusicRecommenderAPI") \
            .config("spark.driver.memory", "1g") \
            .config("spark.executor.memory", "1g") \
            .getOrCreate()
        
        self.df = None
        self.df_pandas = None
        self.feature_columns = [
            'danceability', 'energy', 'loudness', 'speechiness',
            'acousticness', 'instrumentalness', 'liveness', 'valence', 'tempo'
        ]
        self.features_scaled = None
        self.scaler = None
        
    def load_data_from_hdfs(self):
        """Load data from HDFS"""
        print("Loading data from HDFS...")
        hdfs_path = "hdfs://namenode:9000/data/spotify_data.csv"
        
        try:
            self.df = self.spark.read.csv(hdfs_path, header=True, inferSchema=True)
            print(f"Successfully loaded {self.df.count()} songs from HDFS")
        except Exception as e:
            print(f"HDFS load failed: {e}")
            print("Falling back to local file...")
            self.df = self.spark.read.csv("/data/spotify_data.csv", header=True, inferSchema=True)
            print(f"Loaded {self.df.count()} songs from local filesystem")
    
    def prepare_features(self):
        """Prepare and normalize features for similarity calculation"""
        print("Preparing features for recommendation...")
        
        # Convert to Pandas for faster similarity calculations
        # Cast columns to double first to handle any string values
        from pyspark.sql.types import DoubleType
        for col_name in self.feature_columns:
            self.df = self.df.withColumn(col_name, self.df[col_name].cast(DoubleType()))
            
        self.df_pandas = self.df.select(
            'track_id', 'track_name', 'artists', 'album_name',
            'duration_ms', 'popularity', *self.feature_columns
        ).toPandas()
        
        # Remove rows with missing features
        self.df_pandas = self.df_pandas.dropna(subset=self.feature_columns)
        
        print(f"Prepared {len(self.df_pandas)} songs for recommendations")
        
        # Normalize features using StandardScaler
        self.scaler = StandardScaler()
        features_array = self.df_pandas[self.feature_columns].values
        self.features_scaled = self.scaler.fit_transform(features_array)
        
        print("Features normalized and ready!")
    
    def search_songs(self, query, limit=10):
        """Search for songs by name (autocomplete)"""
        if self.df_pandas is None:
            return []
        
        # Case-insensitive search
        query_lower = query.lower()
        matches = self.df_pandas[
            self.df_pandas['track_name'].str.lower().str.contains(query_lower, na=False)
        ].head(limit)
        
        results = []
        for _, row in matches.iterrows():
            results.append({
                'track_id': row['track_id'],
                'track_name': row['track_name'],
                'artists': row['artists'],
                'album_name': row['album_name']
            })
        
        return results
    
    def calculate_similarity(self, song_name, top_n=20, min_similarity=0.80):
        """
        Calculate song similarity and return recommendations
        
        Args:
            song_name: Name of the song to find similar tracks for
            top_n: Maximum number of recommendations (default 20)
            min_similarity: Minimum similarity threshold (default 0.80 = 80%)
        
        Returns:
            List of similar songs with similarity scores >= min_similarity
        """
        if self.df_pandas is None or self.features_scaled is None:
            raise Exception("Recommender not initialized. Call prepare_features() first.")
        
        # Find the song
        song_lower = song_name.lower()
        song_matches = self.df_pandas[
            self.df_pandas['track_name'].str.lower() == song_lower
        ]
        
        if song_matches.empty:
            # Try partial match
            song_matches = self.df_pandas[
                self.df_pandas['track_name'].str.lower().str.contains(song_lower, na=False)
            ]
            
            if song_matches.empty:
                return []
        
        # Get the first match
        song_idx = song_matches.index[0]
        song_features = self.features_scaled[song_idx].reshape(1, -1)
        
        # Calculate cosine similarity with all songs
        similarities = cosine_similarity(song_features, self.features_scaled)[0]
        
        # Create list of (index, similarity) tuples
        similar_indices = [(i, sim) for i, sim in enumerate(similarities) if i != song_idx]
        
        # Filter by minimum similarity threshold (80%)
        similar_indices = [(i, sim) for i, sim in similar_indices if sim >= min_similarity]
        
        # Sort by similarity (descending)
        similar_indices.sort(key=lambda x: x[1], reverse=True)
        
        # Take top N (max 20)
        similar_indices = similar_indices[:top_n]
        
        # Build recommendations list
        recommendations = []
        for idx, similarity in similar_indices:
            song_data = self.df_pandas.iloc[idx]
            recommendations.append({
                'track_id': song_data['track_id'],
                'track_name': song_data['track_name'],
                'artists': song_data['artists'],
                'album_name': song_data['album_name'],
                'duration_ms': int(song_data['duration_ms']),
                'popularity': int(song_data['popularity']) if pd.notna(song_data['popularity']) else 0,
                'similarity': float(similarity)
            })
        
        return recommendations
    
    def get_stats(self):
        """Get statistics about the loaded dataset"""
        if self.df_pandas is None:
            return {}
        
        return {
            'total_songs': len(self.df_pandas),
            'unique_artists': self.df_pandas['artists'].nunique(),
            'avg_duration_ms': int(self.df_pandas['duration_ms'].mean()),
            'features_used': self.feature_columns
        }
