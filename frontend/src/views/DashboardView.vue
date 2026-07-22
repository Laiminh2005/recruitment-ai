<script setup>
import { computed, onMounted, ref } from 'vue'
import {
  CheckCircle2,
  ChevronRight,
  Clock3,
  Eye,
  Headphones,
  LoaderCircle,
  TriangleAlert,
} from '@lucide/vue'
import StatusBadge from '../components/StatusBadge.vue'
import { fetchInteractions } from '../api/http'

const processingStatuses = new Set([
  'queued',
  'quality_checking',
  'ready_for_transcription',
  'transcribing',
  'transcribed',
  'analyzing',
  'indexing',
])

const interactions = ref([])
const isLoading = ref(false)
const loadError = ref('')

const totalAudios = computed(() => interactions.value.length)
const indexedCount = computed(
  () => interactions.value.filter((interaction) => interaction.processingStatus === 'indexed').length,
)
const processingCount = computed(
  () => interactions.value.filter((interaction) => processingStatuses.has(interaction.processingStatus)).length,
)
const manualReviewCount = computed(
  () => interactions.value.filter((interaction) => interaction.processingStatus === 'manual_review').length,
)

const stats = computed(() => [
  {
    label: 'Total Audios',
    value: isLoading.value ? '...' : totalAudios.value,
    caption: 'Loaded from backend',
    icon: Headphones,
    tone: 'indigo',
  },
  {
    label: 'Indexed',
    value: isLoading.value ? '...' : indexedCount.value,
    caption: `${percentage(indexedCount.value, totalAudios.value)}% of total`,
    icon: CheckCircle2,
    tone: 'green',
  },
  {
    label: 'Processing',
    value: isLoading.value ? '...' : processingCount.value,
    caption: 'Active in pipeline',
    icon: Clock3,
    tone: 'blue',
  },
  {
    label: 'Manual Review',
    value: isLoading.value ? '...' : manualReviewCount.value,
    caption: 'Needs attention',
    icon: TriangleAlert,
    tone: 'orange',
  },
])

const recentInteractions = computed(() =>
  [...interactions.value]
    .sort((a, b) => toTimestamp(b.createdAtRaw) - toTimestamp(a.createdAtRaw))
    .slice(0, 6),
)

function percentage(value, total) {
  if (!total) {
    return 0
  }

  return ((value / total) * 100).toFixed(1)
}

function toTimestamp(value) {
  if (!value) {
    return 0
  }

  const timestamp = new Date(value).getTime()
  return Number.isNaN(timestamp) ? 0 : timestamp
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

function normalizeResponse(data) {
  const list = Array.isArray(data)
    ? data
    : data?.results || data?.interactions || data?.data || data?.items || []

  return Array.isArray(list) ? list.map(normalizeInteraction) : []
}

function normalizeInteraction(item, index) {
  const processingStatus = item?.processing_status || item?.pipeline_status || item?.status || 'queued'

  return {
    id: item?.id || item?.interaction_id || item?._id || `interaction-${index + 1}`,
    candidateId: item?.candidate_id || item?.candidate?.id || item?.candidate || '-',
    campaignId: item?.campaign_id || item?.campaign?.id || item?.campaign || '-',
    processingStatus,
    qualityScore: item?.audio_quality_score ?? item?.quality_score ?? null,
    suitabilityScore: item?.analysis_suitability_score ?? item?.suitability_score ?? null,
    createdAtRaw: item?.created_at || item?.createdAt || item?.timestamp || '',
    createdAt: formatDate(item?.created_at || item?.createdAt || item?.timestamp),
  }
}

async function loadDashboard() {
  isLoading.value = true
  loadError.value = ''

  try {
    const data = await fetchInteractions()
    interactions.value = normalizeResponse(data)
  } catch (error) {
    loadError.value =
      error?.response?.data?.detail ||
      error?.response?.data?.message ||
      error?.message ||
      'Could not load dashboard data.'
    interactions.value = []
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

onMounted(loadDashboard)
</script>

<template>
  <section class="page-stack">
    <div class="metric-grid">
      <article v-for="stat in stats" :key="stat.label" class="metric-card app-card">
        <div>
          <p class="metric-label">{{ stat.label }}</p>
          <strong class="metric-value">{{ stat.value }}</strong>
          <p class="metric-caption">{{ stat.caption }}</p>
        </div>
        <div class="metric-icon" :class="`metric-icon--${stat.tone}`">
          <component :is="stat.icon" :size="24" />
        </div>
      </article>
    </div>

    <p v-if="loadError" class="error-banner">{{ loadError }}</p>

    <section class="app-card data-card">
      <div class="card-header">
        <h2>Recent Interactions</h2>
        <RouterLink class="text-link" to="/interactions">
          View all
          <ChevronRight :size="17" />
        </RouterLink>
      </div>

      <div v-if="isLoading" class="empty-state">
        <LoaderCircle class="spin" :size="34" />
        <h2>Loading dashboard data</h2>
        <p>Fetching latest interactions from backend.</p>
      </div>

      <div v-else-if="recentInteractions.length === 0" class="empty-state">
        <Headphones :size="34" />
        <h2>No interactions yet</h2>
        <p>Upload audio to start building dashboard metrics.</p>
      </div>

      <div v-else class="table-shell">
        <table class="data-table">
          <thead>
            <tr>
              <th>Candidate ID</th>
              <th>Campaign</th>
              <th>Status</th>
              <th>Quality Score</th>
              <th>Suitability Score</th>
              <th>Created At</th>
              <th>Action</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="interaction in recentInteractions" :key="interaction.id">
              <td>
                <strong>{{ interaction.candidateId }}</strong>
              </td>
              <td class="mono">{{ interaction.campaignId }}</td>
              <td>
                <StatusBadge :status="interaction.processingStatus" />
              </td>
              <td :class="scoreClass(interaction.qualityScore)">
                {{ interaction.qualityScore ?? '-' }}
              </td>
              <td :class="scoreClass(interaction.suitabilityScore)">
                {{ interaction.suitabilityScore ?? '-' }}
              </td>
              <td class="mono">{{ interaction.createdAt }}</td>
              <td>
                <RouterLink class="icon-link" :to="`/interactions/${interaction.id}`">
                  <Eye :size="16" />
                  <span>View</span>
                </RouterLink>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>
  </section>
</template>
