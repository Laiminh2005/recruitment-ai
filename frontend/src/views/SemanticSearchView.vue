<script setup>
import { computed, ref } from 'vue'
import { AlertCircle, Eye, LoaderCircle, Search } from '@lucide/vue'
import { semanticSearch } from '../api/http'

const query = ref('')
const limit = ref(5)
const results = ref([])
const hasSearched = ref(false)
const isLoading = ref(false)
const errorMessage = ref('')

const canSearch = computed(() => query.value.trim().length > 0 && !isLoading.value)

function normalizeResults(data) {
  const list = Array.isArray(data) ? data : data?.results || data?.matches || data?.data || []

  return Array.isArray(list)
    ? list.map((item, index) => {
        const payload = item?.payload || {}

        return {
          id: item?.id || payload.id || `${payload.interaction_id || 'result'}-${index}`,
          score: item?.score ?? item?.similarity ?? payload.score ?? null,
          text: item?.text || item?.content || item?.transcript || payload.text || payload.content || '',
          interactionId: item?.interaction_id || payload.interaction_id || payload.interaction || '-',
          transcriptId: item?.transcript_id || payload.transcript_id || '-',
          start: item?.start ?? item?.start_time ?? payload.start ?? payload.start_time ?? null,
          end: item?.end ?? item?.end_time ?? payload.end ?? payload.end_time ?? null,
          candidateId: item?.candidate_id || payload.candidate_id || payload.candidate || '-',
          campaignId: item?.campaign_id || payload.campaign_id || payload.campaign || '-',
          chunkIndex: item?.chunk_index ?? payload.chunk_index ?? index + 1,
        }
      })
    : []
}

function formatScore(score) {
  if (score === null || score === undefined || score === '') {
    return '-'
  }

  const numericScore = Number(score)
  if (Number.isNaN(numericScore)) {
    return String(score)
  }

  if (numericScore <= 1) {
    return `${Math.round(numericScore * 100)}%`
  }

  return numericScore.toFixed(2)
}

function hasValue(value) {
  return value !== null && value !== undefined && value !== ''
}

function hasInteractionTarget(result) {
  return hasValue(result.interactionId) && result.interactionId !== '-'
}

function formatTimeRange(result) {
  const start = hasValue(result.start) ? result.start : '-'
  const end = hasValue(result.end) ? result.end : '-'
  return `${start} - ${end}`
}

async function runSearch() {
  if (!canSearch.value) {
    return
  }

  hasSearched.value = true
  isLoading.value = true
  errorMessage.value = ''
  results.value = []

  try {
    const data = await semanticSearch(query.value.trim(), limit.value)
    results.value = normalizeResults(data)
  } catch (error) {
    errorMessage.value =
      error?.response?.data?.detail ||
      error?.response?.data?.message ||
      error?.message ||
      'Semantic search failed. Please try again.'
  } finally {
    isLoading.value = false
  }
}

function handleKeydown(event) {
  if ((event.metaKey || event.ctrlKey) && event.key === 'Enter') {
    runSearch()
  }
}
</script>

<template>
  <section class="page-stack search-page">
    <section class="app-card search-card">
      <label class="form-field">
        <span>Natural Language Query</span>
        <textarea
          v-model="query"
          class="textarea-control"
          rows="4"
          placeholder="e.g. What documents does the candidate need to prepare for the interview?"
          @keydown="handleKeydown"
        ></textarea>
      </label>

      <div class="search-actions-row">
        <label class="limit-control">
          <span>Results limit</span>
          <select v-model="limit" class="form-control compact-select">
            <option :value="5">5</option>
            <option :value="10">10</option>
            <option :value="20">20</option>
          </select>
        </label>

        <button class="primary-button" type="button" :disabled="!canSearch" @click="runSearch">
          <LoaderCircle v-if="isLoading" class="spin" :size="18" />
          <Search v-else :size="18" />
          <span>Search</span>
        </button>
      </div>
    </section>

    <section v-if="!hasSearched && !isLoading" class="empty-state">
      <Search :size="34" />
      <h2>No search yet</h2>
      <p>Enter a natural language query to search across all indexed transcripts.</p>
    </section>

    <section v-else-if="isLoading" class="empty-state">
      <LoaderCircle class="spin" :size="34" />
      <h2>Searching transcripts</h2>
      <p>Matching your query against indexed transcript chunks.</p>
    </section>

    <section v-else-if="errorMessage" class="app-card error-state">
      <AlertCircle :size="28" />
      <div>
        <h2>Search error</h2>
        <p>{{ errorMessage }}</p>
      </div>
    </section>

    <section v-else-if="results.length === 0" class="empty-state">
      <Search :size="34" />
      <h2>No results found</h2>
      <p>Try a broader query or increase the result limit.</p>
    </section>

    <section v-else class="results-stack">
      <article v-for="result in results" :key="result.id" class="app-card result-list-card">
        <div class="result-list-header">
          <div>
            <p class="eyebrow">Chunk {{ result.chunkIndex }}</p>
            <h2>{{ result.interactionId }}</h2>
          </div>
          <span class="score-pill">Score {{ formatScore(result.score) }}</span>
        </div>
        <p class="result-text">{{ result.text }}</p>
        <div class="result-list-footer">
          <div class="result-meta">
            <span>Candidate {{ result.candidateId }}</span>
            <span>Campaign {{ result.campaignId }}</span>
            <span v-if="result.transcriptId !== '-'">Transcript {{ result.transcriptId }}</span>
            <span v-if="hasValue(result.start) || hasValue(result.end)">Time {{ formatTimeRange(result) }}</span>
          </div>

          <RouterLink
            v-if="hasInteractionTarget(result)"
            class="secondary-button result-action-button"
            :to="`/interactions/${result.interactionId}`"
          >
            <Eye :size="17" />
            <span>View Interaction</span>
          </RouterLink>
        </div>
      </article>
    </section>
  </section>
</template>
