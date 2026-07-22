<script setup>
import { computed } from 'vue'
import { Bell, LayoutDashboard, List, Mic, Search, Settings, Upload } from '@lucide/vue'
import { useRoute } from 'vue-router'

const route = useRoute()

const navItems = [
  {
    label: 'Dashboard',
    to: '/dashboard',
    match: '/dashboard',
    icon: LayoutDashboard,
  },
  {
    label: 'Upload Audio',
    to: '/upload',
    match: '/upload',
    icon: Upload,
  },
  {
    label: 'Interactions',
    to: '/interactions',
    match: '/interactions',
    icon: List,
  },
  {
    label: 'Semantic Search',
    to: '/semantic-search',
    match: '/semantic-search',
    icon: Search,
  },
  {
    label: 'Settings',
    to: '/settings',
    match: '/settings',
    icon: Settings,
  },
]

const pageTitle = computed(() => route.meta.title || 'Dashboard')
const pageSubtitle = computed(() => route.meta.subtitle || 'Recruitment audio intelligence')

function isActive(item) {
  if (item.to === '/dashboard') {
    return route.path === '/dashboard'
  }

  return route.path === item.to || route.path.startsWith(`${item.match}/`)
}
</script>

<template>
  <div class="app-shell">
    <aside class="sidebar">
      <div class="brand">
        <div class="brand-mark">
          <Mic :size="21" />
        </div>
        <div>
          <p class="brand-title">Recruitment AI</p>
          <p class="brand-version">v2.1.0</p>
        </div>
      </div>

      <nav class="side-nav" aria-label="Main navigation">
        <RouterLink
          v-for="item in navItems"
          :key="item.to"
          :to="item.to"
          class="side-link"
          :class="{ active: isActive(item) }"
        >
          <component :is="item.icon" :size="20" />
          <span>{{ item.label }}</span>
        </RouterLink>
      </nav>

      <div class="sidebar-user">
        <div class="avatar">AD</div>
        <div>
          <p class="sidebar-user-name">Admin User</p>
          <p class="sidebar-user-email">admin@recruit.ai</p>
        </div>
      </div>
    </aside>

    <div class="app-body">
      <header class="topbar">
        <div class="page-heading">
          <h1>{{ pageTitle }}</h1>
          <p>{{ pageSubtitle }}</p>
        </div>

        <div class="topbar-actions">
          <label class="quick-search">
            <Search :size="18" />
            <input type="search" placeholder="Quick search..." />
          </label>

          <button class="icon-button notification-button" type="button" title="Notifications">
            <Bell :size="19" />
            <span class="notification-dot" aria-hidden="true"></span>
          </button>

          <div class="admin-chip">
            <span class="avatar avatar-small">AD</span>
            <span>Admin</span>
          </div>
        </div>
      </header>

      <main class="main-content">
        <RouterView />
      </main>
    </div>
  </div>
</template>
