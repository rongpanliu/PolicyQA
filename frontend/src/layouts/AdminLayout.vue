<script setup lang="ts">
import { RouterLink, RouterView } from "vue-router";
</script>

<template>
  <div class="admin-layout">
    <aside class="sidebar">
      <div class="brand">
        <span class="seal" aria-hidden="true">政</span>
        <div>
          <strong>后台管理</strong>
          <small>政策智答实验室</small>
        </div>
      </div>
      <nav aria-label="后台管理">
        <RouterLink to="/admin/documents">知识库</RouterLink>
        <RouterLink to="/admin/evaluation">RAG 评估</RouterLink>
      </nav>
      <div class="notice">
        <b>证据约束</b>
        <span>回答仅依据已导入的政策资料，并提供可追溯的原文引用。</span>
      </div>
    </aside>
    <main>
      <div class="admin-toolbar">
        <RouterLink class="switch-link" to="/">
          <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20 12H4m7-7-7 7 7 7" /></svg>
          返回问答
        </RouterLink>
      </div>
      <RouterView />
    </main>
  </div>
</template>
