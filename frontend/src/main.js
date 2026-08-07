import { createApp } from 'vue'
import { createRouter, createWebHistory } from 'vue-router'
import App from './App.vue'
import './style.css'

import HomeView from './views/HomeView.vue'
import ImportView from './views/ImportView.vue'
import JdAnalysisView from './views/JdAnalysisView.vue'
import InterviewView from './views/InterviewView.vue'
import InterviewsView from './views/InterviewsView.vue'
import AnalysisResultView from './views/AnalysisResultView.vue'

const routes = [
  { path: '/', name: 'home', component: HomeView },
  { path: '/import', name: 'import', component: ImportView },
  { path: '/resume/:id/jd', name: 'jd-analysis', component: JdAnalysisView },
  { path: '/resume/:id/interview', name: 'interview', component: InterviewView },
  { path: '/interviews', name: 'interviews', component: InterviewsView },
  { path: '/analysis/:id', name: 'analysis-result', component: AnalysisResultView },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

const app = createApp(App)
app.use(router)
app.mount('#app')
