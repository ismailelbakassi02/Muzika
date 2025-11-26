# Music Recommendation System

A complete big data music recommendation system using Hadoop HDFS, Apache Spark, Flask, and a modern responsive frontend. Built for academic demonstration of distributed storage, machine learning, and full-stack development.

## Features

- **Big Data Storage**: Hadoop HDFS for distributed data storage of 114,000+ songs
- **Machine Learning**: Apache Spark MLlib with KMeans clustering on audio features
- **Smart Recommendations**: Returns up to 20 similar songs with 80% similarity or above
- **Modern UI**: Beautiful, responsive interface with gradients, animations, and glassmorphism
- **Real-time Search**: Autocomplete search with debouncing
- **Docker Orchestration**: Complete setup with Docker Compose

## Technology Stack

- **Storage**: Hadoop HDFS 3.2.1
- **Processing**: Apache Spark 3.5.0
- **Backend**: Flask 3.0.0 + Python 3.9
- **Frontend**: HTML5, CSS3, Vanilla JavaScript
- **ML**: Spark MLlib (KMeans), scikit-learn (cosine similarity)
- **Deployment**: Docker Compose

## Architecture

```
CSV Data (114K songs)
    |
    v
HDFS Storage (distributed blocks)
    |
    v
Spark Training (KMeans clustering on 9 audio features)
    |
    v
Model Saved to HDFS
    |
    v
Flask API (loads model, calculates similarity)
    |
    v
Beautiful Frontend (search + recommendations)
```

## Audio Features Used

The system analyzes 9 audio features for similarity:
- Danceability
- Energy
- Loudness
- Speechiness
- Acousticness
- Instrumentalness
- Liveness
- Valence
- Tempo

## Quick Start

### Prerequisites

- Docker and Docker Compose installed
- At least 8GB RAM available
- Ports 5000, 8080, 9000, 9870 available

### Setup Instructions

1. **Clone or navigate to the project directory**
```bash
cd music-recommendation-system
```

2. **Start all services**
```bash
docker-compose up -d
```

3. **Wait for services to start** (about 2-3 minutes)
```bash
docker-compose logs -f
```

4. **Upload data to HDFS**
```bash
# Access namenode container
docker exec -it namenode bash

# Create directory and upload CSV
hdfs dfs -mkdir -p /data
hdfs dfs -put /data/spotify_data.csv /data/

# Verify upload
hdfs dfs -ls /data
exit
```

5. **Train the model**
```bash
docker exec -it spark-master spark-submit \
  --master spark://spark-master:7077 \
  --executor-memory 2G \
  --driver-memory 1G \
  /opt/spark-apps/train_model.py
```

6. **Access the application**
- **Frontend**: http://localhost:5000
- **HDFS UI**: http://localhost:9870
- **Spark UI**: http://localhost:8080

## Usage

1. Open http://localhost:5000 in your browser
2. Type a song name in the search box
3. Select a song from the autocomplete dropdown
4. View up to 20 similar songs with 80%+ similarity
5. Click "Open in Spotify" to listen to recommended songs

## API Endpoints

### Search Songs
```http
GET /api/search?q={query}
```
Returns autocomplete suggestions

### Get Recommendations
```http
POST /api/recommend
Content-Type: application/json

{
  "song_name": "Song Name"
}
```
Returns up to 20 similar songs with 80%+ similarity

### Health Check
```http
GET /api/health
```
Returns system status

### Statistics
```http
GET /api/stats
```
Returns dataset statistics

## Project Structure

```
music-recommendation-system/
├── docker-compose.yml          # Docker orchestration
├── data/
│   └── spotify_data.csv        # 114K songs dataset
├── spark/
│   └── train_model.py          # Spark training job
├── flask-app/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── app.py                  # Flask REST API
│   ├── recommendation_engine.py # ML recommendation logic
│   ├── templates/
│   │   └── index.html          # Frontend HTML
│   └── static/
│       ├── css/
│       │   └── style.css       # Beautiful modern CSS
│       └── js/
│           └── app.js          # Frontend JavaScript
└── README.md
```

## How It Works

### 1. Data Storage
- 114,000+ songs stored in HDFS
- Distributed across namenode and datanode
- Accessible via HDFS web UI

### 2. Model Training
- Spark reads CSV from HDFS
- Normalizes 9 audio features using StandardScaler
- Trains KMeans model with 50 clusters
- Saves model back to HDFS

### 3. Recommendation Engine
- Loads song data into memory
- Calculates cosine similarity between songs
- Filters results to 80%+ similarity
- Returns maximum 20 recommendations

### 4. Frontend
- Real-time search with 300ms debouncing
- Autocomplete dropdown
- Beautiful song cards with similarity scores
- Responsive design for mobile devices

## Performance

- **Model Training**: ~3-5 minutes for 114K songs
- **API Response**: <2 seconds per recommendation
- **Frontend Load**: <1 second
- **Autocomplete**: <300ms delay

## Troubleshooting

### Services not starting
```bash
# Check logs
docker-compose logs

# Restart services
docker-compose restart
```

### HDFS connection issues
```bash
# Check HDFS status
docker exec -it namenode hdfs dfsadmin -report

# Restart HDFS
docker-compose restart namenode datanode
```

### Spark job fails
```bash
# Check Spark logs
docker logs spark-master
docker logs spark-worker

# Verify Spark UI at http://localhost:8080
```

### Flask app not loading data
```bash
# Check Flask logs
docker logs flask-app

# Restart Flask
docker-compose restart flask-app
```

## Stopping the System

```bash
# Stop all services
docker-compose down

# Stop and remove volumes (clean slate)
docker-compose down -v
```

## Git Setup

```bash
# Initialize repository
git init

# Add files
git add .

# Commit
git commit -m "Initial commit: Music Recommendation System"

# Add remote and push
git remote add origin <your-repo-url>
git push -u origin main
```

## Academic Notes

This project demonstrates:
- **Distributed Storage**: HDFS for big data
- **Distributed Processing**: Spark for ML at scale
- **Machine Learning**: Unsupervised learning (KMeans) + similarity metrics
- **API Design**: RESTful Flask backend
- **Modern Frontend**: Responsive UI with animations
- **DevOps**: Docker Compose orchestration

## License

This is an academic project for educational purposes.

## Acknowledgments

- Spotify for the dataset structure
- Apache Spark and Hadoop communities
- Docker for containerization
