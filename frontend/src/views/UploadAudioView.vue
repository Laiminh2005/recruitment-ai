<script setup>
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'
import { CheckCircle2, FileAudio, LoaderCircle, UploadCloud } from '@lucide/vue'
import StatusBadge from '../components/StatusBadge.vue'
import { uploadAudio } from '../api/http'

const router = useRouter()

const candidateId = ref('C001')
const campaignId = ref('CAM001')
const interactionType = ref('phone_screen')
const audioFile = ref(null)
const fileInput = ref(null)
const isUploading = ref(false)
const uploadError = ref('')
const uploadResult = ref(null)

const canSubmit = computed(
  () => candidateId.value.trim() && campaignId.value.trim() && interactionType.value && audioFile.value,
)

const selectedFileName = computed(() => audioFile.value?.name || '')

function pickFile() {
  fileInput.value?.click()
}

function setFile(file) {
  uploadError.value = ''
  uploadResult.value = null
  audioFile.value = file || null
}

function onFileChange(event) {
  setFile(event.target.files?.[0])
}

function onDrop(event) {
  setFile(event.dataTransfer.files?.[0])
}

function extractInteractionId(data) {
  return (
    data?.interaction_id ||
    data?.interaction?.id ||
    data?.id ||
    data?.data?.interaction_id ||
    data?.data?.id ||
    ''
  )
}

function extractStatus(data) {
  return (
    data?.processing_status ||
    data?.data?.processing_status ||
    data?.interaction?.processing_status ||
    data?.status ||
    'queued'
  )
}

async function submitUpload() {
  if (!canSubmit.value || isUploading.value) {
    return
  }

  isUploading.value = true
  uploadError.value = ''
  uploadResult.value = null

  try {
    const data = await uploadAudio({
      candidateId: candidateId.value.trim(),
      campaignId: campaignId.value.trim(),
      interactionType: interactionType.value,
      audioFile: audioFile.value,
    })

    uploadResult.value = {
      id: extractInteractionId(data),
      status: extractStatus(data),
    }
  } catch (error) {
    uploadError.value =
      error?.response?.data?.detail ||
      error?.response?.data?.message ||
      error?.message ||
      'Upload failed. Please try again.'
  } finally {
    isUploading.value = false
  }
}

function goToDetail() {
  if (uploadResult.value?.id) {
    router.push(`/interactions/${uploadResult.value.id}`)
  }
}
</script>

<template>
  <section class="page-stack narrow-stack">
    <form class="app-card form-card" @submit.prevent="submitUpload">
      <h2>New Audio Submission</h2>

      <div class="form-grid two-columns">
        <label class="form-field">
          <span>Candidate ID</span>
          <input v-model="candidateId" class="form-control" type="text" placeholder="C001" />
        </label>

        <label class="form-field">
          <span>Campaign ID</span>
          <input v-model="campaignId" class="form-control" type="text" placeholder="CAM001" />
        </label>
      </div>

      <label class="form-field">
        <span>Interaction Type</span>
        <select v-model="interactionType" class="form-control">
          <option value="phone_screen">Phone Screen</option>
          <option value="interview">Interview</option>
          <option value="reference_check">Reference Check</option>
        </select>
      </label>

      <div class="form-field">
        <span>Audio File</span>
        <button
          class="upload-dropzone"
          type="button"
          @click="pickFile"
          @dragover.prevent
          @drop.prevent="onDrop"
        >
          <UploadCloud :size="38" />
          <strong>{{ selectedFileName || 'Drag & drop audio file here' }}</strong>
          <span>or click to browse - MP3, WAV, M4A, OGG - Max 200 MB</span>
        </button>
        <input
          ref="fileInput"
          class="sr-only"
          type="file"
          accept="audio/*,.mp3,.wav,.m4a,.ogg"
          @change="onFileChange"
        />
      </div>

      <p v-if="uploadError" class="error-banner">{{ uploadError }}</p>

      <div class="form-actions">
        <button class="primary-button" type="submit" :disabled="!canSubmit || isUploading">
          <LoaderCircle v-if="isUploading" class="spin" :size="18" />
          <UploadCloud v-else :size="18" />
          <span>{{ isUploading ? 'Uploading...' : 'Upload & Process' }}</span>
        </button>
      </div>
    </form>

    <section v-if="uploadResult" class="app-card result-card">
      <div class="result-icon">
        <CheckCircle2 :size="26" />
      </div>
      <div>
        <p class="eyebrow">Upload successful</p>
        <h2>Interaction queued for processing</h2>
        <div class="result-grid">
          <div>
            <span>Interaction ID</span>
            <strong>{{ uploadResult.id || 'Pending from API' }}</strong>
          </div>
          <div>
            <span>Processing Status</span>
            <StatusBadge :status="uploadResult.status" />
          </div>
        </div>
      </div>
      <button class="secondary-button" type="button" :disabled="!uploadResult.id" @click="goToDetail">
        <FileAudio :size="18" />
        <span>Go to Detail</span>
      </button>
    </section>
  </section>
</template>
