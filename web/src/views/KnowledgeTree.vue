<template>
  <div class="max-w-4xl mx-auto px-4 sm:px-6 py-8">
    <div class="mb-6">
      <h1 class="text-2xl font-bold mb-1">知识点树</h1>
      <p class="text-sm text-gray-400">个人思维导图 · 刷题中逐步搭建</p>
    </div>

    <!-- 科目切换 -->
    <div class="flex gap-2 mb-6 flex-wrap">
      <button
        v-for="s in subjects"
        :key="s.code"
        :class="[
          'flex items-center gap-1.5 px-4 py-2 border rounded-lg text-sm font-medium cursor-pointer transition-all',
          activeSubject === s.code
            ? 'bg-indigo-600 text-white border-indigo-600'
            : 'bg-white text-gray-600 border-gray-200 hover:border-indigo-400'
        ]"
        @click="switchSubject(s.code)"
      >
        <span>{{ s.icon }}</span>
        <span>{{ s.label }}</span>
      </button>
    </div>

    <div v-if="loading" class="text-center text-gray-400 py-12">加载中...</div>

    <div v-else class="bg-gray-50 rounded-xl p-6">
      <div v-if="tree.length === 0" class="text-center text-gray-400 py-12">
        <p>暂无知识点数据</p>
        <p class="text-xs mt-2">请先在数据库中初始化知识点</p>
      </div>

      <!-- 树形结构 -->
      <div v-else>
        <TreeNode
          v-for="node in tree"
          :key="node.id"
          :node="node"
          :activeSubject="activeSubject"
        />
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { quizApi, type KnowledgePoint } from '../api/quiz'
import TreeNode from '../components/TreeNode.vue'

const subjects = [
  { code: 'ds', label: '数据结构', icon: '🌲' },
  { code: 'co', label: '计算机组成原理', icon: '🔧' },
  { code: 'os', label: '操作系统', icon: '💻' },
  { code: 'cn', label: '计算机网络', icon: '🌐' },
]

const activeSubject = ref('ds')
const tree = ref<KnowledgePoint[]>([])
const loading = ref(false)

function buildTree(flat: KnowledgePoint[]): KnowledgePoint[] {
  const map = new Map<number, KnowledgePoint>()
  const roots: KnowledgePoint[] = []
  for (const node of flat) {
    map.set(node.id, { ...node, children: [] as KnowledgePoint[] })
  }
  for (const node of map.values()) {
    if (node.parent_id && map.has(node.parent_id)) {
      map.get(node.parent_id)!.children!.push(node)
    } else {
      roots.push(node)
    }
  }
  return roots
}

async function load() {
  loading.value = true
  try {
    const res = await quizApi.getKnowledgePoints(activeSubject.value)
    tree.value = buildTree(res.data)
  } finally {
    loading.value = false
  }
}

function switchSubject(code: string) {
  activeSubject.value = code
  load()
}

onMounted(load)
</script>
