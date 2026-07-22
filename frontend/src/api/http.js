import axios from 'axios'

export const API_BASE_URL = 'http://127.0.0.1:8000'

export const http = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000,
})

export async function uploadAudio({ candidateId, campaignId, interactionType, audioFile }) {
  const formData = new FormData()
  formData.append('candidate_id', candidateId)
  formData.append('campaign_id', campaignId)
  formData.append('interaction_type', interactionType)
  formData.append('audio_file', audioFile)

  const response = await http.post('/api/interactions/upload-audio/', formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
  })

  return response.data
}

export async function fetchInteractions() {
  const response = await http.get('/api/interactions/')
  return response.data
}

export async function fetchInteractionStatus(id) {
  const response = await http.get(`/api/interactions/${id}/status/`)
  return response.data
}

export async function fetchTranscriptByInteraction(id) {
  const response = await http.get(`/api/transcripts/by-interaction/${id}/`)
  return response.data
}

export async function fetchAnalysisByInteraction(id) {
  const response = await http.get(`/api/analysis/by-interaction/${id}/`)
  return response.data
}

export async function semanticSearch(query, limit = 5) {
  const response = await http.post('/api/search/transcripts/', {
    query,
    limit: Number(limit),
  })

  return response.data
}
