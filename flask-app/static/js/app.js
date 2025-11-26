// Music Recommendation System - Frontend JavaScript

const API_BASE = '';
let debounceTimer;

// DOM Elements
const searchInput = document.getElementById('searchInput');
const autocompleteDiv = document.getElementById('autocomplete');
const loadingDiv = document.getElementById('loading');
const errorDiv = document.getElementById('error');
const resultsDiv = document.getElementById('results');
const emptyStateDiv = document.getElementById('emptyState');
const songGrid = document.getElementById('songGrid');
const queryNameSpan = document.getElementById('queryName');
const resultsCountP = document.getElementById('resultsCount');

// Event Listeners
searchInput.addEventListener('input', handleSearchInput);
searchInput.addEventListener('keydown', handleKeyDown);
document.addEventListener('click', closeAutocomplete);

// Handle search input with debouncing
function handleSearchInput(e) {
    const query = e.target.value.trim();
    
    if (query.length < 1) {
        hideAutocomplete();
        return;
    }
    
    // Debounce search requests (300ms)
    clearTimeout(debounceTimer);
    debounceTimer = setTimeout(() => {
        searchSongs(query);
    }, 300);
}

// Handle keyboard navigation
function handleKeyDown(e) {
    if (e.key === 'Enter') {
        const query = e.target.value.trim();
        if (query) {
            hideAutocomplete();
            getRecommendations(query);
        }
    }
}

// Search songs (autocomplete)
async function searchSongs(query) {
    try {
        const response = await fetch(`${API_BASE}/api/search?q=${encodeURIComponent(query)}`);
        const results = await response.json();
        
        if (results.length > 0) {
            showAutocomplete(results);
        } else {
            hideAutocomplete();
        }
    } catch (error) {
        console.error('Search error:', error);
    }
}

// Show autocomplete dropdown
function showAutocomplete(results) {
    autocompleteDiv.innerHTML = '';
    
    results.forEach((song, index) => {
        const item = document.createElement('div');
        item.className = 'autocomplete-item';
        item.style.animationDelay = `${index * 0.05}s`;
        item.innerHTML = `
            <div class="autocomplete-item-title">${escapeHtml(song.track_name)}</div>
            <div class="autocomplete-item-artist">${escapeHtml(song.artists)}</div>
        `;
        item.addEventListener('click', () => {
            searchInput.value = song.track_name;
            hideAutocomplete();
            getRecommendations(song.track_name);
        });
        autocompleteDiv.appendChild(item);
    });
    
    autocompleteDiv.classList.remove('hidden');
}

// Hide autocomplete
function hideAutocomplete() {
    autocompleteDiv.classList.add('hidden');
}

// Close autocomplete when clicking outside
function closeAutocomplete(e) {
    if (!e.target.closest('.search-container')) {
        hideAutocomplete();
    }
}

// Get recommendations
async function getRecommendations(songName) {
    // Show loading state
    showLoading();
    hideError();
    hideResults();
    hideEmptyState();
    
    try {
        const response = await fetch(`${API_BASE}/api/recommend`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ song_name: songName })
        });
        
        const data = await response.json();
        
        if (!response.ok) {
            throw new Error(data.error || 'Failed to get recommendations');
        }
        
        hideLoading();
        displayResults(data);
        
    } catch (error) {
        hideLoading();
        showError(error.message);
    }
}

// Display results
function displayResults(data) {
    queryNameSpan.textContent = data.query;
    resultsCountP.textContent = `${data.count} similar songs found (80%+ similarity)`;
    
    songGrid.innerHTML = '';
    
    data.recommendations.forEach((song, index) => {
        const card = createSongCard(song, index);
        songGrid.appendChild(card);
    });
    
    resultsDiv.classList.remove('hidden');
}

// Create song card
function createSongCard(song, index) {
    const card = document.createElement('div');
    card.className = 'song-card';
    card.style.animationDelay = `${index * 0.1}s`;
    
    card.innerHTML = `
        <div class="song-card-header">
            <div class="song-info">
                <div class="song-title">${escapeHtml(song.track_name)}</div>
                <div class="song-artist">${escapeHtml(song.artists)}</div>
            </div>
            <div class="similarity-badge">${song.similarity_score}% match</div>
        </div>
        
        <div class="song-details">
            <div class="song-detail">
                <svg width="16" height="16" viewBox="0 0 16 16" fill="none">
                    <path d="M8 14A6 6 0 1 0 8 2a6 6 0 0 0 0 12z" stroke="currentColor" stroke-width="1.5"/>
                    <path d="M8 5v3l2 2" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/>
                </svg>
                <span>${song.duration_formatted}</span>
            </div>
            ${song.album_name ? `
            <div class="song-detail">
                <svg width="16" height="16" viewBox="0 0 16 16" fill="none">
                    <rect x="2" y="2" width="12" height="12" rx="2" stroke="currentColor" stroke-width="1.5"/>
                    <circle cx="8" cy="8" r="2" fill="currentColor"/>
                </svg>
                <span>${escapeHtml(song.album_name.substring(0, 20))}${song.album_name.length > 20 ? '...' : ''}</span>
            </div>
            ` : ''}
        </div>
        
        <a href="${song.spotify_url}" target="_blank" rel="noopener noreferrer" class="spotify-link">
            <svg width="16" height="16" viewBox="0 0 16 16" fill="currentColor">
                <path d="M8 0a8 8 0 1 0 0 16A8 8 0 0 0 8 0zm3.669 11.538a.498.498 0 0 1-.686.165c-1.879-1.147-4.243-1.407-7.028-.771a.499.499 0 0 1-.222-.973c3.048-.696 5.662-.397 7.77.892a.5.5 0 0 1 .166.687zm.979-2.178a.624.624 0 0 1-.858.205c-2.15-1.321-5.428-1.704-7.972-.932a.625.625 0 0 1-.362-1.194c2.905-.881 6.517-.454 8.986 1.063a.624.624 0 0 1 .206.858zm.084-2.268C10.154 5.56 5.9 5.419 3.438 6.166a.748.748 0 1 1-.434-1.432c2.825-.857 7.523-.692 10.492 1.07a.747.747 0 1 1-.764 1.288z"/>
            </svg>
            Open in Spotify
        </a>
    `;
    
    return card;
}

// Show loading state
function showLoading() {
    loadingDiv.classList.remove('hidden');
}

// Hide loading state
function hideLoading() {
    loadingDiv.classList.add('hidden');
}

// Show error
function showError(message) {
    errorDiv.textContent = message;
    errorDiv.classList.remove('hidden');
}

// Hide error
function hideError() {
    errorDiv.classList.add('hidden');
}

// Hide results
function hideResults() {
    resultsDiv.classList.add('hidden');
}

// Hide empty state
function hideEmptyState() {
    emptyStateDiv.classList.add('hidden');
}

// Escape HTML to prevent XSS
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// Format duration (ms to MM:SS)
function formatDuration(ms) {
    const seconds = Math.floor(ms / 1000);
    const minutes = Math.floor(seconds / 60);
    const remainingSeconds = seconds % 60;
    return `${minutes}:${remainingSeconds.toString().padStart(2, '0')}`;
}

// Initialize
console.log('Music Recommendation System loaded');
console.log('Search for a song to get started!');
