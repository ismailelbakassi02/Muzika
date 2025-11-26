# Next Steps - Music Recommendation System

## System Status
All Docker containers are now running successfully!

## What to Do Next

### Step 1: Upload Data to HDFS (Required)

Open a new terminal and run:

```bash
# Access the namenode container
docker exec -it namenode bash

# Create directory in HDFS
hdfs dfs -mkdir -p /data

# Upload the CSV file
hdfs dfs -put /data/spotify_data.csv /data/

# Verify the upload
hdfs dfs -ls /data

# Exit the container
exit
```

### Step 2: Train the Model (Required)

```bash
# Run the Spark training job
docker exec -it spark-master spark-submit \
  --master spark://spark-master:7077 \
  --executor-memory 2G \
  --driver-memory 1G \
  /opt/spark-apps/train_model.py
```

This will take 3-5 minutes. You'll see:
- Data loading from HDFS
- Feature preparation
- KMeans training (50 clusters)
- Model saved to HDFS

### Step 3: Access the Application

Once training is complete, open your browser:

- **Music Recommendation App**: http://localhost:5000
- **HDFS Web UI**: http://localhost:9870
- **Spark Web UI**: http://localhost:8080

### Step 4: Test the System

1. Go to http://localhost:5000
2. Type a song name (e.g., "Love Story")
3. Select from autocomplete
4. View up to 20 similar songs with 80%+ similarity
5. Click "Open in Spotify" to listen

## Troubleshooting

### Check Container Logs
```bash
# View all logs
docker-compose logs

# View specific service
docker logs flask-app
docker logs spark-master
docker logs namenode
```

### Restart Services
```bash
# Restart all
docker-compose restart

# Restart specific service
docker-compose restart flask-app
```

### Stop Everything
```bash
docker-compose down
```

## Important Notes

- The system requires the model to be trained before recommendations work
- Training only needs to be done once (model is saved to HDFS)
- If you restart containers, the model persists in HDFS
- The Flask app will try to load data from HDFS automatically

## System URLs

- Frontend: http://localhost:5000
- HDFS UI: http://localhost:9870
- Spark UI: http://localhost:8080
- API Health: http://localhost:5000/api/health
- API Stats: http://localhost:5000/api/stats
