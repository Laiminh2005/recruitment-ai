import { createRouter, createWebHistory } from 'vue-router'

import MainLayout from '../layouts/MainLayout.vue'
import DashboardView from '../views/DashboardView.vue'
import UploadAudioView from '../views/UploadAudioView.vue'
import InteractionsView from '../views/InteractionsView.vue'
import InteractionDetailView from '../views/InteractionDetailView.vue'
import SemanticSearchView from '../views/SemanticSearchView.vue'
import SettingsView from '../views/SettingsView.vue'

const routes = [
  {
    path: '/',
    component: MainLayout,
    children: [
      {
        path: '',
        redirect: '/dashboard',
      },
      {
        path: 'dashboard',
        name: 'dashboard',
        component: DashboardView,
        meta: {
          title: 'Dashboard',
          subtitle: 'Overview of recruitment audio processing',
        },
      },
      {
        path: 'upload',
        name: 'upload-audio',
        component: UploadAudioView,
        meta: {
          title: 'Upload Audio',
          subtitle: 'Submit a recruitment call for AI processing',
        },
      },
      {
        path: 'interactions',
        name: 'interactions',
        component: InteractionsView,
        meta: {
          title: 'Interactions',
          subtitle: 'All recruitment audio interactions',
        },
      },
      {
        path: 'interactions/:id',
        name: 'interaction-detail',
        component: InteractionDetailView,
        meta: {
          title: 'Interaction Detail',
          subtitle: 'View audio quality, transcript, analysis and Qdrant indexing',
        },
      },
      {
        path: 'semantic-search',
        name: 'semantic-search',
        component: SemanticSearchView,
        meta: {
          title: 'Semantic Search',
          subtitle: 'Find transcript segments using natural language',
        },
      },
      {
        path: 'settings',
        name: 'settings',
        component: SettingsView,
        meta: {
          title: 'Settings',
          subtitle: 'System configuration and backend status',
        },
      },
    ],
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

export default router