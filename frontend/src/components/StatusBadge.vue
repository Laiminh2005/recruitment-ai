<script setup>
import { computed } from 'vue'

const props = defineProps({
  status: {
    type: String,
    default: 'queued',
  },
})

const labels = {
  queued: 'Queued',
  quality_checking: 'Quality Checking',
  ready_for_transcription: 'Ready',
  transcribing: 'Transcribing',
  transcribed: 'Transcribed',
  analyzing: 'Analyzing',
  indexing: 'Indexing',
  indexed: 'Indexed',
  manual_review: 'Manual Review',
  transcription_failed: 'Transcription Failed',
  analysis_failed: 'Analysis Failed',
  indexing_failed: 'Indexing Failed',
}

const tones = {
  queued: 'neutral',
  quality_checking: 'blue',
  ready_for_transcription: 'blue',
  transcribing: 'purple',
  transcribed: 'green',
  analyzing: 'amber',
  indexing: 'blue',
  indexed: 'green',
  manual_review: 'orange',
  transcription_failed: 'red',
  analysis_failed: 'red',
  indexing_failed: 'red',
}

const normalizedStatus = computed(() => String(props.status || 'queued').trim().toLowerCase())

const label = computed(() => {
  if (labels[normalizedStatus.value]) {
    return labels[normalizedStatus.value]
  }

  return normalizedStatus.value
    .split('_')
    .filter(Boolean)
    .map((word) => word.charAt(0).toUpperCase() + word.slice(1))
    .join(' ')
})

const tone = computed(() => tones[normalizedStatus.value] || 'neutral')
</script>

<template>
  <span class="status-badge" :class="`status-badge--${tone}`">
    {{ label }}
  </span>
</template>

<style scoped>
.status-badge {
  display: inline-flex;
  min-height: 26px;
  align-items: center;
  justify-content: center;
  border: 1px solid transparent;
  border-radius: 999px;
  padding: 3px 12px;
  font-size: 14px;
  font-weight: 700;
  line-height: 1;
  white-space: nowrap;
}

.status-badge--green {
  border-color: #86efac;
  background: #ecfdf5;
  color: #00845d;
}

.status-badge--purple {
  border-color: #ddd6fe;
  background: #f5f3ff;
  color: #4f26e8;
}

.status-badge--amber {
  border-color: #fde68a;
  background: #fffbeb;
  color: #b45309;
}

.status-badge--orange {
  border-color: #fed7aa;
  background: #fff7ed;
  color: #c2410c;
}

.status-badge--red {
  border-color: #fecaca;
  background: #fef2f2;
  color: #dc2626;
}

.status-badge--blue {
  border-color: #bfdbfe;
  background: #eff6ff;
  color: #2563eb;
}

.status-badge--neutral {
  border-color: #dbe3ee;
  background: #f3f6f9;
  color: #334155;
}
</style>
