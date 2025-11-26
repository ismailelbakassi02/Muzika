"""
Flask REST API for Music Recommendation System
Provides endpoints for search and recommendations
"""

from flask import Flask, render_template, request, jsonify
from flask_cors import CORS
import sys
import time

# Add paths for importing recommendation engine
sys.path.insert(0, '/app')

from recommendation_engine import MusicRecommender

app = Flask(__name__)
CORS(app)

# Initialize recommender globally (loads once on startup)
print("Initializing Music Recommender...")
recommender = None

def init_recommender():
    global recommender
    if recommender is None:
        try:
            recommender = MusicRecommender()
            # Wait for HDFS to be ready
            max_retries = 5
            for i in range(max_retries):
                try:
                    recommender.load_data_from_hdfs()
                    recommender.prepare_features()
                    print("Recommender initialized successfully!")
                    break
                except Exception as e:
                    if i < max_retries - 1:
                        print(f"Waiting for HDFS... (attempt {i+1}/{max_retries})")
                        time.sleep(10)
                    else:
                        raise e
        except Exception as e:
            print(f"Error initializing recommender: {e}")
            # Fallback: load from local file
            print("Trying local file fallback...")
            recommender = MusicRecommender()
            recommender.df = recommender.spark.read.csv("/data/spotify_data.csv", header=True, inferSchema=True)
            recommender.prepare_features()

# Initialize on startup
init_recommender()

@app.route('/')
def home():
    """Serve the frontend"""
    return render_template('index.html')

@app.route('/api/search', methods=['GET'])
def search_songs():
    """Search songs by name (autocomplete)"""
    query = request.args.get('q', '').strip()
    
    if len(query) < 1:
        return jsonify([])
    
    try:
        results = recommender.search_songs(query)
        return jsonify(results)
    except Exception as e:
        print(f"Error in search: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/recommend', methods=['POST'])
def get_recommendations():
    """Get song recommendations based on similarity (max 20 songs, 80% similarity or above)"""
    data = request.json
    song_name = data.get('song_name', '').strip()
    
    if not song_name:
        return jsonify({'error': 'Song name is required'}), 400
    
    try:
        # Get up to 20 recommendations with 80% similarity or above
        recommendations = recommender.calculate_similarity(
            song_name, 
            top_n=20, 
            min_similarity=0.80
        )
        
        if not recommendations:
            return jsonify({'error': f'No similar songs found for "{song_name}" (80% similarity threshold)'}), 404
        
        # Format response with Spotify URLs and additional info
        formatted_results = []
        for song in recommendations:
            formatted_results.append({
                'track_id': song['track_id'],
                'track_name': song['track_name'],
                'artists': song['artists'],
                'album_name': song['album_name'],
                'duration_ms': song['duration_ms'],
                'duration_formatted': format_duration(song['duration_ms']),
                'similarity_score': round(song['similarity'] * 100, 1),
                'spotify_url': f"https://open.spotify.com/intl-fr/track/{song['track_id']}"
            })
        
        return jsonify({
            'query': song_name,
            'count': len(formatted_results),
            'recommendations': formatted_results
        })
    
    except Exception as e:
        print(f"Error getting recommendations: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'recommender_initialized': recommender is not None,
        'total_songs': len(recommender.df_pandas) if recommender and recommender.df_pandas is not None else 0
    })

@app.route('/api/stats', methods=['GET'])
def get_stats():
    """Get dataset statistics"""
    try:
        stats = recommender.get_stats()
        return jsonify(stats)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

def format_duration(ms):
    """Convert milliseconds to MM:SS format"""
    seconds = ms // 1000
    minutes = seconds // 60
    remaining_seconds = seconds % 60
    return f"{minutes}:{remaining_seconds:02d}"

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
