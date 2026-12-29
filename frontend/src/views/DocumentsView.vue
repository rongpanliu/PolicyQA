<script setup lang="ts">
import { onMounted, ref } from "vue";
import { api } from "../api";

const documents = ref<any[]>([]);
const file = ref<File>();
const topic = ref("");
const effectiveDate = ref("");
const busy = ref(false);
const error = ref("");

function getErrorMessage(exc: any) {
  const detail = exc.response?.data?.detail;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    return detail.map((item) => item.msg).filter(Boolean).join("；");
  }
  return exc.message || "上传失败，请确认后端服务已启动";
}

async function load() {
  documents.value = (await api.get("/documents/")).data;
}
function choosePdf(event: Event) {
  const input = event.target as HTMLInputElement;
  const selected = input.files?.[0];
  input.value = "";
  if (!selected) return;
  const valid = /\.pdf$/i.test(selected.name);
  file.value = valid ? selected : undefined;
  error.value = valid ? "" : "仅支持上传 PDF 文档";
}
async function upload() {
  if (!file.value) return;
  const normalizedTopic = topic.value.trim();
  if (!normalizedTopic) {
    error.value = "请先填写政策主题";
    return;
  }
  busy.value = true;
  error.value = "";
  const form = new FormData();
  form.append("file", file.value);
  form.append("topic", normalizedTopic);
  if (effectiveDate.value) form.append("effective_date", effectiveDate.value);
  try {
    await api.post("/documents/", form);
    file.value = undefined;
  } catch (exc: any) {
    error.value = getErrorMessage(exc);
  } finally {
    busy.value = false;
    await load();
  }
}
async function retry(id: string) {
  busy.value = true;
  error.value = "";
  try {
    await api.post(`/documents/${id}/retry`);
  } catch (exc: any) {
    error.value = getErrorMessage(exc);
  } finally {
    busy.value = false;
    await load();
  }
}
async function remove(id: string) {
  await api.delete(`/documents/${id}`);
  await load();
}
async function rebuild() {
  busy.value = true;
  error.value = "";
  try {
    await api.post("/documents/rebuild");
    await load();
  } catch (exc: any) {
    error.value = getErrorMessage(exc);
  } finally {
    busy.value = false;
  }
}
onMounted(load);
</script>

<template>
  <section class="page">
    <header class="page-header">
      <div>
        <p class="eyebrow">KNOWLEDGE BASE</p>
        <h1>政策知识库</h1>
        <p>上传、重试和重建索引时，文档分块会发送至 OpenAI 生成向量。</p>
      </div>
      <button class="secondary" :disabled="busy" @click="rebuild">重建索引</button>
    </header>
    <div class="grid two">
      <div class="card">
        <h2>导入政策资料</h2>
        <label>政策主题<input v-model="topic" required placeholder="例如：人才服务" /></label>
        <label>生效日期<input v-model="effectiveDate" type="date" /></label>
        <label class="drop">
          <input
            type="file"
            accept=".pdf,application/pdf"
            :disabled="busy"
            @change="choosePdf"
          />
          <b>{{ file?.name || "选择 PDF 文档" }}</b>
          <span>单个文件不超过 20 MB，上传后由 MinerU 转为 Markdown 并切分</span>
        </label>
        <p v-if="error" class="error">{{ error }}</p>
        <button :disabled="!file || !topic.trim() || busy" @click="upload">
          {{ busy ? "处理中…" : "上传并建立索引" }}
        </button>
      </div>
      <div class="card">
        <div class="card-title">
          <h2>文档列表</h2><span>{{ documents.length }} 份</span>
        </div>
        <div v-if="!documents.length" class="empty">尚未导入资料</div>
        <div v-for="doc in documents" :key="doc.id" class="document-row">
          <div>
            <b>{{ doc.filename }}</b>
            <small v-if="doc.status === 'failed'" class="error">{{ doc.error_message }}</small>
            <span>
              {{ doc.topic || "未分类" }}
              <template v-if="doc.effective_date"> · 生效日期 {{ doc.effective_date }}</template>
              · {{ doc.chunk_count }} 个检索分块
            </span>
          </div>
          <span :class="['badge', doc.status]">{{ doc.status }}</span>
          <button
            v-if="doc.status === 'failed' && !doc.chunk_count && doc.error_message !== '清理文档失败'"
            class="secondary" :disabled="busy" @click="retry(doc.id)"
          >重试</button>
          <button class="text danger" :disabled="busy" @click="remove(doc.id)">删除</button>
        </div>
      </div>
    </div>
  </section>
</template>
