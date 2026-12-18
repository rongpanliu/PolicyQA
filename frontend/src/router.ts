import { createRouter, createWebHistory } from "vue-router";
import ChatView from "./views/ChatView.vue";
import AdminLayout from "./layouts/AdminLayout.vue";
import DocumentsView from "./views/DocumentsView.vue";
import EvaluationView from "./views/EvaluationView.vue";

export default createRouter({
  history: createWebHistory(),
  scrollBehavior: () => ({ top: 0 }),
  routes: [
    { path: "/", component: ChatView },
    {
      path: "/admin",
      component: AdminLayout,
      children: [
        { path: "", redirect: "/admin/documents" },
        { path: "documents", component: DocumentsView },
        { path: "evaluation", component: EvaluationView },
      ],
    },
    // 保留旧版页面书签。
    { path: "/documents", redirect: "/admin/documents" },
    { path: "/evaluation", redirect: "/admin/evaluation" },
  ],
});

