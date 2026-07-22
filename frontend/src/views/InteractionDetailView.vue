<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ArrowLeft, Brain, CheckCircle2, Database, FileText, Headphones, LoaderCircle } from '@lucide/vue'
import StatusBadge from '../components/StatusBadge.vue'
import {
  fetchAnalysisByInteraction,
  fetchInteractionStatus,
  fetchTranscriptByInteraction,
} from '../api/http'

const route = useRoute()
const router = useRouter()
const isLoading = ref(false)
const loadError = ref('')
const pollTimer = ref(null)
const transcriptState = ref('idle')
const transcriptMessage = ref('')
const transcriptionError = ref('')
const transcriptionStartedAt = ref('')

const nonFinalStatuses = new Set([
  'queued',
  'quality_checking',
  'ready_for_transcription',
  'transcribing',
  'transcribed',
  'analyzing',
  'indexing',
])

const transcriptProcessingStatuses = new Set([
  'queued',
  'quality_checking',
  'ready_for_transcription',
  'transcribing',
  'transcribed',
  'analyzing',
  'indexing',
])

const detail = ref({
  id: route.params.id,
  candidateId: 'C001',
  campaignId: 'CAM001',
  type: 'Phone Screen',
  status: 'indexed',
  createdAt: '2024-07-04 09:12',
})

const quality = ref({
  score: 85,
  level: 'Good',
  result: 'Clear speech, low background noise, stable volume.',
  duration: '-',
})

const analysis = ref({
  suitabilityScore: 90,
  recommendation: 'Strong match',
  summary:
    'Candidate communicates clearly, confirms required documents, and matches the current campaign requirements.',
  signals: ['Clear communication', 'Relevant experience', 'Available for next round'],
})

const indexInfo = ref({
  status: 'indexed',
  collection: 'transcript_chunks',
  chunks: 39,
  embeddingModel: 'paraphrase-multilingual-MiniLM-L12-v2',
  finishedAt: '',
})

const transcriptSegments = ref([])

const headerFacts = computed(() => [
  { label: 'Candidate ID', value: detail.value.candidateId },
  { label: 'Campaign ID', value: detail.value.campaignId },
  { label: 'Interaction Type', value: detail.value.type },
  { label: 'Created At', value: detail.value.createdAt },
])

const elapsedTime = computed(() => {
  if (!transcriptionStartedAt.value) {
    return ''
  }

  const startedAt = new Date(transcriptionStartedAt.value).getTime()
  if (Number.isNaN(startedAt)) {
    return ''
  }

  const elapsedSeconds = Math.max(0, Math.floor((Date.now() - startedAt) / 1000))
  return formatDuration(elapsedSeconds)
})

const transcriptProcessingFacts = computed(() => {
  const facts = [
    {
      label: 'Current Status',
      value: detail.value.status,
      isStatus: true,
    },
  ]

  if (quality.value.duration && quality.value.duration !== '-') {
    facts.push({
      label: 'Audio Duration',
      value: quality.value.duration,
    })
  }

  if (elapsedTime.value) {
    facts.push({
      label: 'Elapsed Time',
      value: elapsedTime.value,
    })
  }

  return facts
})

function firstValue(...values) {
  return values.find((value) => value !== undefined && value !== null && value !== '')
}

function formatDate(value) {
  if (!value) {
    return '-'
  }

  const date = new Date(value)
  if (Number.isNaN(date.getTime())) {
    return String(value)
  }

  return date.toISOString().slice(0, 16).replace('T', ' ')
}

function titleCase(value) {
  return String(value || '')
    .replaceAll('_', ' ')
    .replace(/\b\w/g, (letter) => letter.toUpperCase())
}

function formatReasons(value) {
  if (!value) {
    return ''
  }

  if (Array.isArray(value)) {
    return value.filter(Boolean).join(', ')
  }

  return String(value)
}

function formatDuration(value) {
  if (value === undefined || value === null || value === '') {
    return '-'
  }

  const seconds = Number(value)
  if (!Number.isFinite(seconds) || seconds < 0) {
    return String(value)
  }

  const totalSeconds = Math.round(seconds)
  const hours = Math.floor(totalSeconds / 3600)
  const minutes = Math.floor((totalSeconds % 3600) / 60)
  const remainingSeconds = totalSeconds % 60
  const pad = (number) => String(number).padStart(2, '0')

  if (hours > 0) {
    return `${pad(hours)}:${pad(minutes)}:${pad(remainingSeconds)}`
  }

  return `${pad(minutes)}:${pad(remainingSeconds)}`
}

function normalizeStatus(status) {
  return String(status || '').trim().toLowerCase()
}

function isNonFinalStatus(status) {
  return nonFinalStatuses.has(normalizeStatus(status))
}

function getErrorMessage(error, fallback) {
  return (
    error?.response?.data?.detail ||
    error?.response?.data?.message ||
    error?.message ||
    fallback
  )
}

function formatTimeRange(start, end) {
  const startTime = formatDuration(start)
  const endTime = formatDuration(end)

  if (startTime !== '-' && endTime !== '-') {
    return `${startTime} - ${endTime}`
  }

  if (startTime !== '-') {
    return startTime
  }

  if (endTime !== '-') {
    return endTime
  }

  return '-'
}

function updateTranscriptState() {
  const status = normalizeStatus(detail.value.status)

  if (transcriptSegments.value.length > 0) {
    transcriptState.value = 'ready'
    transcriptMessage.value = ''
    return
  }

  if (status === 'transcription_failed') {
    transcriptState.value = 'failed'
    transcriptMessage.value = 'Transcription failed'
    return
  }

  if (status === 'indexed') {
    transcriptState.value = 'empty'
    transcriptMessage.value = 'No transcript available'
    return
  }

  if (transcriptProcessingStatuses.has(status)) {
    transcriptState.value = 'processing'
    transcriptMessage.value = 'WhisperX is converting audio to text. Please wait...'
    return
  }

  transcriptState.value = 'empty'
  transcriptMessage.value = 'No transcript available'
}

function applyStatusData(data) {
  if (!data || typeof data !== 'object') {
    return
  }

  detail.value = {
    ...detail.value,
    id: firstValue(data.id, data.interaction_id, detail.value.id),
    candidateId: firstValue(data.candidate_id, data.candidate?.id, detail.value.candidateId),
    campaignId: firstValue(data.campaign_id, data.campaign?.id, detail.value.campaignId),
    type: titleCase(firstValue(data.interaction_type, data.type, detail.value.type)),
    status: firstValue(data.processing_status, data.status, data.pipeline_status, detail.value.status),
    createdAt: formatDate(firstValue(data.created_at, data.createdAt, detail.value.createdAt)),
  }

  transcriptionStartedAt.value = firstValue(
    data.transcription_started_at,
    data.status?.transcription_started_at,
    transcriptionStartedAt.value,
  )
  transcriptionError.value = firstValue(
    data.transcription_error,
    data.status?.transcription_error,
    data.error,
    transcriptionError.value,
  )

  quality.value = {
    ...quality.value,
    score: firstValue(data.quality_score, data.audio_quality_score, quality.value.score),
    level: firstValue(data.audio_quality_level, data.quality_level, quality.value.level),
    result: firstValue(
      formatReasons(data.audio_quality_reasons),
      data.quality_summary,
      data.audio_quality_summary,
      quality.value.result,
    ),
    duration: formatDuration(
      firstValue(
        data.audio_metadata?.duration_sec,
        data.status?.audio_metadata?.duration_sec,
        data.duration_sec,
        data.duration,
        data.audio_duration,
      ),
    ),
  }

  indexInfo.value = {
    ...indexInfo.value,
    status: firstValue(data.index_status, data.qdrant_status, data.processing_status, data.status, indexInfo.value.status),
    collection: firstValue(data.qdrant_collection, data.collection, indexInfo.value.collection),
    chunks: firstValue(
      data.qdrant_indexed_chunks,
      data.chunks_count,
      data.chunk_count,
      data.indexed_chunks,
      indexInfo.value.chunks,
    ),
    finishedAt: formatDate(firstValue(data.qdrant_indexing_finished_at, indexInfo.value.finishedAt)),
  }

  updateTranscriptState()
}

function applyAnalysisData(data) {
  if (!data || typeof data !== 'object') {
    return
  }

  const rawSignals = firstValue(data.signals, data.key_points, data.strengths, data.highlights, analysis.value.signals)
  const signals = Array.isArray(rawSignals) ? rawSignals : String(rawSignals).split('\n').filter(Boolean)

  analysis.value = {
    suitabilityScore: firstValue(
      data.analysis_suitability_score,
      data.suitability_score,
      data.candidate_suitability_score,
      data.score,
      analysis.value.suitabilityScore,
    ),
    recommendation: firstValue(data.recommendation, data.verdict, analysis.value.recommendation),
    summary: firstValue(data.summary, data.analysis_summary, data.notes, analysis.value.summary),
    signals,
  }

  quality.value = {
    ...quality.value,
    score: firstValue(data.quality_score, data.audio_quality_score, quality.value.score),
    level: firstValue(data.audio_quality_level, data.quality_level, quality.value.level),
    result: firstValue(
      formatReasons(data.audio_quality_reasons),
      data.quality_summary,
      data.audio_quality_summary,
      quality.value.result,
    ),
  }
}

function normalizeTranscript(data) {
  const list = Array.isArray(data) ? data : data?.segments || []

  if (Array.isArray(list) && list.length) {
    return list
      .map((segment, index) => ({
        time: formatTimeRange(
          firstValue(segment.start, segment.start_time),
          firstValue(segment.end, segment.end_time),
        ),
        speaker: firstValue(segment.speaker, segment.role, 'Segment'),
        text: firstValue(segment.text, ''),
        order: index + 1,
      }))
      .filter((segment) => segment.text)
  }

  return []
}

async function loadAnalysis() {
  try {
    const data = await fetchAnalysisByInteraction(route.params.id)
    applyAnalysisData(data)
  } catch {
    // Analysis can legitimately be unavailable while the pipeline is still running.
  }
}

async function loadTranscript() {
  try {
    const data = await fetchTranscriptByInteraction(route.params.id)
    transcriptSegments.value = normalizeTranscript(data)
    updateTranscriptState()
  } catch (error) {
    const status = normalizeStatus(detail.value.status)

    transcriptSegments.value = []

    if (status === 'transcription_failed') {
      updateTranscriptState()
      return
    }

    if (error?.response?.status === 404 && status === 'transcribing') {
      transcriptState.value = 'still-generating'
      transcriptMessage.value = 'Transcript is still being generated.'
      return
    }

    if (error?.response?.status === 404 && transcriptProcessingStatuses.has(status)) {
      updateTranscriptState()
      return
    }

    if (status === 'indexed') {
      transcriptState.value = 'empty'
      transcriptMessage.value = 'No transcript available'
      return
    }

    transcriptState.value = 'error'
    transcriptMessage.value = getErrorMessage(error, 'Could not load transcript.')
  }
}

function stopPolling() {
  if (pollTimer.value) {
    clearInterval(pollTimer.value)
    pollTimer.value = null
  }
}

function syncPolling() {
  if (!isNonFinalStatus(detail.value.status)) {
    stopPolling()
    return
  }

  if (pollTimer.value) {
    return
  }

  pollTimer.value = window.setInterval(pollStatus, 5000)
}

async function pollStatus() {
  try {
    const previousStatus = normalizeStatus(detail.value.status)
    const data = await fetchInteractionStatus(route.params.id)
    applyStatusData(data)
    const currentStatus = normalizeStatus(detail.value.status)

    if (currentStatus === 'indexed' && previousStatus !== 'indexed') {
      await Promise.allSettled([loadTranscript(), loadAnalysis()])
    }

    if (currentStatus === 'transcription_failed') {
      transcriptSegments.value = []
      updateTranscriptState()
    }

    syncPolling()
  } catch {
    syncPolling()
  }
}

async function loadDetail() {
  isLoading.value = true
  loadError.value = ''
  transcriptSegments.value = []
  transcriptState.value = 'idle'
  transcriptMessage.value = ''

  const id = route.params.id

  try {
    const statusData = await fetchInteractionStatus(id)
    applyStatusData(statusData)
    await Promise.allSettled([loadTranscript(), loadAnalysis()])
    syncPolling()
  } catch (error) {
    loadError.value = getErrorMessage(error, 'Could not load interaction detail.')
    updateTranscriptState()
  } finally {
    isLoading.value = false
  }
}

function backToInteractions() {
  router.push('/interactions')
}

onMounted(loadDetail)
onBeforeUnmount(stopPolling)
</script>

<template>
  <section class="page-stack">
    <button class="back-button" type="button" @click="backToInteractions">
      <ArrowLeft :size="18" />
      <span>Back to Interactions</span>
    </button>

    <p v-if="loadError" class="info-banner">{{ loadError }}</p>

    <section class="app-card detail-header-card">
      <div>
        <p class="eyebrow">Interaction</p>
        <h2>{{ detail.id }}</h2>
        <StatusBadge :status="detail.status" />
      </div>
      <div class="detail-facts">
        <div v-for="fact in headerFacts" :key="fact.label">
          <span>{{ fact.label }}</span>
          <strong>{{ fact.value }}</strong>
        </div>
      </div>
      <LoaderCircle v-if="isLoading" class="spin detail-loader" :size="22" />
    </section>

    <div class="detail-grid">
      <section class="app-card detail-card">
        <div class="detail-card-title">
          <Headphones :size="20" />
          <h2>Audio Quality</h2>
        </div>
        <strong class="large-score">{{ quality.score ?? '-' }}</strong>
        <p>{{ quality.result }}</p>
        <div class="small-stat-row">
          <span>Level</span>
          <strong>{{ quality.level ?? '-' }}</strong>
        </div>
        <div class="small-stat-row">
          <span>Duration</span>
          <strong>{{ quality.duration }}</strong>
        </div>
      </section>

      <section class="app-card detail-card">
        <div class="detail-card-title">
          <Brain :size="20" />
          <h2>AI Analysis</h2>
        </div>
        <strong class="large-score">{{ analysis.suitabilityScore ?? '-' }}</strong>
        <p>{{ analysis.summary }}</p>
        <ul class="signal-list">
          <li v-for="signal in analysis.signals" :key="signal">
            <CheckCircle2 :size="16" />
            <span>{{ signal }}</span>
          </li>
        </ul>
      </section>

      <section class="app-card detail-card">
        <div class="detail-card-title">
          <Database :size="20" />
          <h2>Qdrant Index</h2>
        </div>
        <StatusBadge :status="indexInfo.status" />
        <div class="small-stat-row">
          <span>Collection</span>
          <strong>{{ indexInfo.collection }}</strong>
        </div>
        <div class="small-stat-row">
          <span>Chunks</span>
          <strong>{{ indexInfo.chunks ?? '-' }}</strong>
        </div>
        <div v-if="indexInfo.finishedAt && indexInfo.finishedAt !== '-'" class="small-stat-row">
          <span>Finished At</span>
          <strong>{{ indexInfo.finishedAt }}</strong>
        </div>
        <div class="small-stat-row">
          <span>Embedding</span>
          <strong>{{ indexInfo.embeddingModel }}</strong>
        </div>
      </section>
    </div>

    <section class="app-card transcript-card">
      <div class="detail-card-title">
        <FileText :size="20" />
        <h2>Transcript Timeline</h2>
      </div>

      <div v-if="transcriptState === 'ready'" class="timeline">
        <article v-for="segment in transcriptSegments" :key="`${segment.time}-${segment.text}`" class="timeline-item">
          <div class="timeline-pin"></div>
          <div class="timeline-content">
            <div class="timeline-meta">
              <span class="mono">{{ segment.time }}</span>
              <strong>{{ segment.speaker }}</strong>
            </div>
            <p>{{ segment.text }}</p>
          </div>
        </article>
      </div>

      <div v-else-if="transcriptState === 'idle' || isLoading" class="empty-state transcript-state">
        <LoaderCircle class="spin" :size="34" />
        <h2>Loading transcript</h2>
      </div>

      <div v-else-if="transcriptState === 'processing'" class="empty-state transcript-state">
        <LoaderCircle class="spin" :size="34" />
        <h2>Transcript is processing</h2>
        <p>{{ transcriptMessage }}</p>
        <div class="transcript-status-grid">
          <div v-for="fact in transcriptProcessingFacts" :key="fact.label" class="small-stat-row">
            <span>{{ fact.label }}</span>
            <StatusBadge v-if="fact.isStatus" :status="fact.value" />
            <strong v-else>{{ fact.value }}</strong>
          </div>
        </div>
      </div>

      <div v-else-if="transcriptState === 'still-generating'" class="empty-state transcript-state">
        <LoaderCircle class="spin" :size="34" />
        <h2>Transcript is still being generated.</h2>
        <div class="transcript-status-grid">
          <div v-for="fact in transcriptProcessingFacts" :key="fact.label" class="small-stat-row">
            <span>{{ fact.label }}</span>
            <StatusBadge v-if="fact.isStatus" :status="fact.value" />
            <strong v-else>{{ fact.value }}</strong>
          </div>
        </div>
      </div>

      <div v-else-if="transcriptState === 'failed'" class="error-state transcript-error-state">
        <div>
          <h2>Transcription failed</h2>
          <p>{{ transcriptionError || 'No transcription error details were provided.' }}</p>
        </div>
      </div>

      <div v-else-if="transcriptState === 'error'" class="error-state transcript-error-state">
        <div>
          <h2>Could not load transcript</h2>
          <p>{{ transcriptMessage }}</p>
        </div>
      </div>

      <div v-else class="empty-state transcript-state">
        <FileText :size="34" />
        <h2>No transcript available</h2>
      </div>
    </section>
  </section>
</template>
