<script setup>
import { computed, onMounted, ref } from 'vue'
import { Eye, Filter, LoaderCircle, RefreshCw, Search } from '@lucide/vue'
import StatusBadge from '../components/StatusBadge.vue'
import { fetchInteractions } from '../api/http'

const statusOptions = [
  { label: 'All Status', value: 'all' },
  { label: 'Queued', value: 'queued' },
  { label: 'Quality Checking', value: 'quality_checking' },
  { label: 'Ready', value: 'ready_for_transcription' },
  { label: 'Transcribing', value: 'transcribing' },
  { label: 'Transcribed', value: 'transcribed' },
  { label: 'Analyzing', value: 'analyzing' },
  { label: 'Indexing', value: 'indexing' },
  { label: 'Indexed', value: 'indexed' },
  { label: 'Manual Review', value: 'manual_review' },
  { label: 'Transcription Failed', value: 'transcription_failed' },
  { label: 'Analysis Failed', value: 'analysis_failed' },
  { label: 'Indexing Failed', value: 'indexing_failed' },
]

const fallbackInteractions = [
  {
    id: 'INT-0041',
    candidateId: 'C001',
    campaignId: 'CAM001',
    type: 'Phone Screen',
    status: 'indexed',
    qualityScore: 85,
    suitabilityScore: 90,
    chunks: 39,
    createdAt: '2024-07-04 09:12',
  },
  {
    id: 'INT-0040',
    candidateId: 'C002',
    campaignId: 'CAM001',
    type: 'Interview',
    status: 'indexed',
    qualityScore: 91,
    suitabilityScore: 78,
    chunks: 52,
    createdAt: '2024-07-04 08:47',
  },
  {
    id: 'INT-0039',
    candidateId: 'C003',
    campaignId: 'CAM002',
    type: 'Phone Screen',
    status: 'transcribing',
    qualityScore: null,
    suitabilityScore: null,
    chunks: null,
    createdAt: '2024-07-04 08:30',
  },
  {
    id: 'INT-0038',
    candidateId: 'C004',
    campaignId: 'CAM002',
    type: 'Interview',
    status: 'manual_review',
    qualityScore: 62,
    suitabilityScore: 55,
    chunks: 21,
    createdAt: '2024-07-03 16:22',
  },
  {
    id: 'INT-0037',
    candidateId: 'C005',
    campaignId: 'CAM003',
    type: 'Reference Check',
    status: 'indexed',
    qualityScore: 88,
    suitabilityScore: 82,
    chunks: 34,
    createdAt: '2024-07-03 15:11',
  },
  {
    id: 'INT-0036',
    candidateId: 'C006',
    campaignId: 'CAM003',
    type: 'Phone Screen',
    status: 'queued',
    qualityScore: null,
    suitabilityScore: null,
    chunks: null,
    createdAt: '2024-07-03 14:55',
  },
  {
    id: 'INT-0035',
    candidateId: 'C007',
    campaignId: 'CAM001',
    type: 'Interview',
    status: 'indexed',
    qualityScore: 79,
    suitabilityScore: 95,
    chunks: 61,
    createdAt: '2024-07-03 13:21',
  },
  {
    id: 'INT-0034',
    candidateId: 'C008',
    campaignId: 'CAM002',
    type: 'Phone Screen',
    status: 'analyzing',
    qualityScore: 77,
    suitabilityScore: null,
    chunks: null,
    createdAt: '2024-07-03 10:44',
  },
]

const searchTerm = ref('')
const selectedStatus = ref('all')
const interactions = ref(fallbackInteractions)
const isLoading = ref(false)
const loadError = ref('')

const filteredInteractions = computed(() => {
  const term = searchTerm.value.trim().toLowerCase()

  return interactions.value.filter((interaction) => {
    const matchesStatus = selectedStatus.value === 'all' || interaction.status === selectedStatus.value
    const haystack = [
      interaction.id,
      interaction.candidateId,
      interaction.campaignId,
      interaction.type,
      interaction.status,
    ]
      .join(' ')
      .toLowerCase()
    const matchesSearch = !term || haystack.includes(term)

    return matchesStatus && matchesSearch
  })
})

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

function normalizeInteraction(item, index) {
  const analysis = item?.analysis || item?.ai_analysis || {}

  return {
    id: item?.id || item?.interaction_id || item?._id || `INT-${String(index + 1).padStart(4, '0')}`,
    candidateId: item?.candidate_id || item?.candidate?.id || item?.candidate || 'Unknown',
    campaignId: item?.campaign_id || item?.campaign?.id || item?.campaign || '-',
    type: titleCase(item?.interaction_type || item?.type || 'phone_screen'),
    status: item?.processing_status || item?.status || item?.pipeline_status || 'queued',
    qualityScore:
      item?.quality_score ??
      item?.audio_quality_score ??
      analysis?.quality_score ??
      analysis?.audio_quality_score ??
      null,
    suitabilityScore:
      item?.analysis_suitability_score ??
      item?.suitability_score ??
      item?.suitability ??
      analysis?.analysis_suitability_score ??
      analysis?.suitability_score ??
      analysis?.candidate_suitability_score ??
      null,
    chunks: item?.qdrant_indexed_chunks ?? item?.chunks_count ?? item?.chunk_count ?? item?.indexed_chunks ?? null,
    createdAt: formatDate(item?.created_at || item?.createdAt || item?.timestamp),
  }
}

function normalizeResponse(data) {
  const list = Array.isArray(data)
    ? data
    : data?.results || data?.interactions || data?.data || data?.items || []

  return Array.isArray(list) ? list.map(normalizeInteraction) : []
}

async function loadInteractions() {
  isLoading.value = true
  loadError.value = ''

  try {
    const data = await fetchInteractions()
    const normalized = normalizeResponse(data)
    interactions.value = normalized.length ? normalized : fallbackInteractions
  } catch (error) {
    loadError.value =
      error?.response?.data?.detail ||
      error?.response?.data?.message ||
      'Could not load backend interactions. Showing demo data.'
    interactions.value = fallbackInteractions
  } finally {
    isLoading.value = false
  }
}

function scoreClass(score) {
  if (score === null || score === undefined) {
    return 'muted'
  }

  if (score >= 85) {
    return 'score-good'
  }

  if (score >= 70) {
    return 'score-warning'
  }

  return 'score-danger'
}

onMounted(loadInteractions)
</script>

<template>
  <section class="page-stack">
    <div class="toolbar-row">
      <label class="input-shell search-control">
        <Search :size="18" />
        <input v-model="searchTerm" type="search" placeholder="Search candidate or ID..." />
      </label>

      <label class="input-shell filter-control">
        <Filter :size="18" />
        <select v-model="selectedStatus">
          <option v-for="option in statusOptions" :key="option.value" :value="option.value">
            {{ option.label }}
          </option>
        </select>
      </label>

      <button class="secondary-button" type="button" :disabled="isLoading" @click="loadInteractions">
        <LoaderCircle v-if="isLoading" class="spin" :size="18" />
        <RefreshCw v-else :size="18" />
        <span>Refresh</span>
      </button>

      <span class="toolbar-count">{{ filteredInteractions.length }} results</span>
    </div>

    <p v-if="loadError" class="info-banner">{{ loadError }}</p>

    <section class="app-card data-card">
      <div class="table-shell">
        <table class="data-table interactions-table">
          <thead>
            <tr>
              <th>ID</th>
              <th>Candidate</th>
              <th>Campaign</th>
              <th>Type</th>
              <th>Status</th>
              <th>Audio Quality</th>
              <th>Suitability</th>
              <th>Chunks</th>
              <th>Action</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="interaction in filteredInteractions" :key="interaction.id">
              <td class="mono">{{ interaction.id }}</td>
              <td>
                <strong>{{ interaction.candidateId }}</strong>
              </td>
              <td class="mono">{{ interaction.campaignId }}</td>
              <td>{{ interaction.type }}</td>
              <td>
                <StatusBadge :status="interaction.status" />
              </td>
              <td :class="scoreClass(interaction.qualityScore)">
                {{ interaction.qualityScore ?? '-' }}
              </td>
              <td :class="scoreClass(interaction.suitabilityScore)">
                {{ interaction.suitabilityScore ?? '-' }}
              </td>
              <td>{{ interaction.chunks ?? '-' }}</td>
              <td>
                <RouterLink class="icon-link icon-only-link" :to="`/interactions/${interaction.id}`" title="View Detail">
                  <Eye :size="17" />
                  <span class="sr-only">View Detail</span>
                </RouterLink>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>
  </section>
</template>
