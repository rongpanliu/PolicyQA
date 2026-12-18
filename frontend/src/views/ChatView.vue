<script setup lang="ts">
import { nextTick, onMounted, reactive, ref } from "vue";
import { RouterLink } from "vue-router";
import { api, streamChat, type Citation } from "../api";

type Message = {
  id?: string;
  role: "user" | "assistant";
  content: string;
  citations?: Citation[];
  refused?: boolean;
};

type ConversationSummary = {
  id: string;
  title: string;
  updated_at: string;
};

const WELCOME_MESSAGE: Message = {
  role: "assistant",
  content:
    "",
};

const question = ref("");
const loading = ref(false);
const loadingHistory = ref(true);
const historyOpen = ref(false);
const stage = ref("");
const conversationId = ref<string>();
const conversations = ref<ConversationSummary[]>([]);
const messages = ref<Message[]>([{ ...WELCOME_MESSAGE }]);
const messagesElement = ref<HTMLElement>();

async function scrollToBottom() {
  await nextTick();
  messagesElement.value?.scrollTo({
    top: messagesElement.value.scrollHeight,
    behavior: "smooth",
  });
}

async function loadConversations() {
  conversations.value = (await api.get("/chat/conversations")).data;
}

async function openConversation(id: string) {
  if (loading.value) return;
  loadingHistory.value = true;
  try {
    const { data } = await api.get(`/chat/conversations/${id}`);
    conversationId.value = data.id;
    localStorage.setItem("gov-rag-conversation-id", data.id);
    messages.value = data.messages;
    historyOpen.value = false;
    await scrollToBottom();
  } finally {
    loadingHistory.value = false;
  }
}

function newConversation() {
  if (loading.value) return;
  historyOpen.value = false;
  conversationId.value = undefined;
  localStorage.removeItem("gov-rag-conversation-id");
  messages.value = [{ ...WELCOME_MESSAGE }];
}

async function removeConversation(id: string) {
  if (loading.value) return;
  await api.delete(`/chat/conversations/${id}`);
  if (conversationId.value === id) newConversation();
  await loadConversations();
}

async function send() {
  const text = question.value.trim();
  if (!text || loading.value || loadingHistory.value) return;
  messages.value.push({ role: "user", content: text });
  const reply = reactive<Message>({ role: "assistant", content: "" });
  messages.value.push(reply);
  question.value = "";
  loading.value = true;
  await scrollToBottom();
  try {
    await streamChat(
      {
        question: text,
        conversation_id: conversationId.value,
        filters: {},
      },
      (name, data) => {
        if (name === "status") stage.value = data.message;
        if (name === "token") reply.content += data.content;
        if (name === "done") {
          reply.id = data.message_id;
          reply.citations = data.citations;
          reply.refused = data.refused;
          conversationId.value = data.conversation_id;
          localStorage.setItem("gov-rag-conversation-id", data.conversation_id);
          void loadConversations();
        }
        if (name === "error") throw new Error(data.message);
      },
    );
  } catch (error: any) {
    reply.content = `请求失败：${error.message}`;
  } finally {
    stage.value = "";
    loading.value = false;
    await scrollToBottom();
  }
}

onMounted(async () => {
  try {
    await loadConversations();
    const savedId = localStorage.getItem("gov-rag-conversation-id");
    const target = conversations.value.find((item) => item.id === savedId)
      ?? conversations.value[0];
    if (target) await openConversation(target.id);
  } finally {
    loadingHistory.value = false;
  }
});
</script>

<template>
  <div class="chat-layout" :class="{ 'history-open': historyOpen }" @keydown.esc="historyOpen = false">
    <header class="chat-toolbar">
      <div class="chat-heading">
        <button
          class="history-toggle"
          aria-controls="history"
          :aria-expanded="historyOpen"
          :aria-label="historyOpen ? '关闭历史会话' : '显示历史会话'"
          @click="historyOpen = !historyOpen"
        >
          <svg viewBox="0 0 24 24" aria-hidden="true">
            <path :d="historyOpen ? 'M5 5l14 14M19 5 5 19' : 'M3 6h18M3 12h18M3 18h18'" />
          </svg>
        </button>
<!--        <h1></h1>-->
<!--        <span class="status"><i></i> </span>-->
      </div>
      <RouterLink class="switch-link" to="/admin" @click="historyOpen = false">
        <svg viewBox="0 0 24 24" aria-hidden="true">
          <rect x="3" y="3" width="7" height="7" rx="1" />
          <rect x="14" y="3" width="7" height="7" rx="1" />
          <rect x="3" y="14" width="7" height="7" rx="1" />
          <rect x="14" y="14" width="7" height="7" rx="1" />
        </svg>
        后台管理
      </RouterLink>
    </header>

    <aside id="history" class="conversation-panel" aria-label="会话管理">
      <div class="brand">
        <span class="seal" aria-hidden="true">政</span>
        <div>
          <strong>政策咨询智能助手</strong>
          <small></small>
        </div>
      </div>
      <button class="new-chat" :disabled="loading || loadingHistory" @click="newConversation">
        <span aria-hidden="true">＋</span> 新聊天
      </button>
      <h2>最近</h2>
      <div class="history-list">
        <div v-if="!loadingHistory && !conversations.length" class="conversation-empty">暂无历史会话</div>
        <div
          v-for="item in conversations"
          :key="item.id"
          :class="['conversation-item', { active: item.id === conversationId }]"
        >
          <button class="conversation-open" :disabled="loading || loadingHistory" @click="openConversation(item.id)">
            <b>{{ item.title }}</b>
            <span>{{ new Date(item.updated_at).toLocaleString() }}</span>
          </button>
          <button class="conversation-delete" :disabled="loading || loadingHistory" title="删除会话" :aria-label="'删除会话 ' + item.title" @click="removeConversation(item.id)">
            ×
          </button>
        </div>
      </div>
    </aside>
    <main class="chat-panel">
      <div ref="messagesElement" class="messages">
        <div v-if="loadingHistory" class="history-loading">正在恢复历史会话…</div>
        <div v-if="!conversationId && messages.length === 1" v-show="!loadingHistory" class="welcome">
          <svg viewBox="0 0 80 68" aria-hidden="true">
            <path d="M6 57h68M11 51h58M14 23h52M9 17 40 4l31 13H9ZM18 29v16m10-16v16m12-16v16m12-16v16m10-16v16" />
            <path d="M32 63h16" class="accent" />
          </svg>
          <h2>你想了解什么？</h2>
          <p>{{ WELCOME_MESSAGE.content }}</p>
        </div>
        <article
          v-else
          v-for="(message, index) in messages"
          :key="index"
          :class="['message', message.role, { refused: message.refused }]"
        >
          <b>{{ message.role === "user" ? "咨询者" : "政策助手" }}</b>
          <p>{{ message.content || "正在组织有依据的回答…" }}</p>
          <details v-if="message.citations?.length" class="citations">
            <summary>查看 {{ message.citations.length }} 条政策依据</summary>
            <div v-for="item in message.citations" :key="item.chunk_id" class="citation">
              <b>[{{ item.label }}] {{ item.filename }}</b>
              <span>{{ item.section }} {{ item.page ? `第 ${item.page} 页` : "" }}</span>
              <p>{{ item.quote }}</p>
            </div>
          </details>
        </article>
      </div>
      <div v-if="stage" class="stage" role="status">{{ stage }}</div>
      <form class="composer" @submit.prevent="send">
        <textarea
          v-model="question"
          aria-label="政策问题"
          rows="2"
          placeholder="发消息...."
          @keydown.ctrl.enter="send"
        />
        <button :disabled="loading || loadingHistory">{{ loading ? "检索中" : "发送问题" }}</button>
      </form>
    </main>
  </div>
</template>
