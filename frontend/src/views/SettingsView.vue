<script setup>
import { Brain, CheckCircle2, ClipboardList, Database, Layers, Mic, Radio, Server } from '@lucide/vue'
import { API_BASE_URL } from '../api/http'

const backendStatus = [
  {
    name: 'MongoDB',
    icon: Database,
    status: 'Connected',
  },
  {
    name: 'Redis',
    icon: Radio,
    status: 'Connected',
  },
  {
    name: 'Qdrant',
    icon: Layers,
    status: 'Connected',
  },
]

const configItems = [
  {
    label: 'Embedding Model',
    value: 'paraphrase-multilingual-MiniLM-L12-v2',
    icon: Brain,
  },
  {
    label: 'WhisperX Model',
    value: 'small',
    icon: Mic,
  },
  {
    label: 'Qdrant Collection',
    value: 'transcript_chunks',
    icon: ClipboardList,
  },
  {
    label: 'API Base URL',
    value: API_BASE_URL,
    icon: Server,
  },
]
</script>

<template>
  <section class="page-stack settings-stack">
    <section class="app-card settings-card">
      <div class="settings-list">
        <div v-for="service in backendStatus" :key="service.name" class="settings-row">
          <div class="settings-name">
            <span class="settings-icon">
              <component :is="service.icon" :size="19" />
            </span>
            <strong>{{ service.name }}</strong>
          </div>
          <span class="connected-state">
            <CheckCircle2 :size="16" />
            {{ service.status }}
          </span>
        </div>
      </div>
    </section>

    <section class="app-card settings-card">
      <div class="detail-card-title">
        <ClipboardList :size="20" />
        <h2>Configuration</h2>
      </div>

      <div class="config-grid">
        <label v-for="item in configItems" :key="item.label" class="form-field readonly-field">
          <span>
            <component :is="item.icon" :size="16" />
            {{ item.label }}
          </span>
          <input class="form-control" type="text" :value="item.value" readonly />
        </label>
      </div>
    </section>
  </section>
</template>
