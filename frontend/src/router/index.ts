import { createRouter, createWebHistory } from 'vue-router'

import HomePage from '../pages/HomePage.vue'
import ArticleDetailPage from '../pages/ArticleDetailPage.vue'
import ComparePage from '../pages/ComparePage.vue'
import PropagationPage from '../pages/PropagationPage.vue'
import WorkflowPage from '../pages/WorkflowPage.vue'
import AnalyzePage from '../pages/AnalyzePage.vue'
import LoginPage from '../pages/LoginPage.vue'
import RegisterPage from '../pages/RegisterPage.vue'
import ProfilePage from '../pages/ProfilePage.vue'
import DashboardPage from '../pages/DashboardPage.vue'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', name: 'home', component: HomePage },
    { path: '/analyze', name: 'analyze', component: AnalyzePage },
    { path: '/login', name: 'login', component: LoginPage },
    { path: '/register', name: 'register', component: RegisterPage },
    { path: '/profile', name: 'profile', component: ProfilePage },
    { path: '/dashboard', name: 'dashboard', component: DashboardPage },
    { path: '/article/:id', name: 'article', component: ArticleDetailPage, props: true },
    { path: '/compare', name: 'compare', component: ComparePage },
    { path: '/propagation', name: 'propagation', component: PropagationPage },
    { path: '/workflow', name: 'workflow', component: WorkflowPage },
  ],
})

export default router

