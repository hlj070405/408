<template>
  <div class="text-sm">
    <div class="group flex items-center gap-2 py-1.5 px-2 rounded-md transition-colors hover:bg-violet-50">
      <span v-if="node.children?.length" class="cursor-pointer text-[0.65rem] text-gray-400 w-4 select-none" @click="expanded = !expanded">
        {{ expanded ? '▼' : '▶' }}
      </span>
      <span v-else class="w-4"></span>
      <span class="font-mono text-xs text-gray-400 min-w-[5rem]">{{ node.code }}</span>
      <span class="flex-1">{{ node.name }}</span>
      <div class="flex gap-1.5 opacity-0 group-hover:opacity-100 transition-opacity">
        <router-link
          :to="`/quiz?knowledge_point_id=${node.id}`"
          class="px-2 py-0.5 rounded border border-indigo-500 text-indigo-600 text-[0.7rem] no-underline font-semibold transition hover:bg-indigo-600 hover:text-white hover:no-underline"
          title="按此知识点刷题"
        >刷题</router-link>
        <router-link
          :to="`/ai-chat?knowledge_point_id=${node.id}`"
          class="px-2 py-0.5 rounded border border-purple-500 text-purple-600 text-[0.7rem] no-underline font-semibold transition hover:bg-purple-600 hover:text-white hover:no-underline"
          title="向 AI 提问此知识点"
        >AI 提问</router-link>
      </div>
    </div>
    <div v-if="expanded && node.children?.length" class="ml-6 border-l border-dashed border-gray-300 pl-3">
      <TreeNode
        v-for="child in node.children"
        :key="child.id"
        :node="child"
      />
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import type { KnowledgePoint } from '../api/quiz'

defineProps<{ node: KnowledgePoint }>()
const expanded = ref(true)
</script>
