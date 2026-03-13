import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { apiClient } from '@/api'

export const useExpenditureStore = defineStore('expenditure', () => {
  const expenditures = ref([])
  const loading = ref(false)

  // 既存のタグ一覧を取得 (入力補完用)
  const allTags = computed(() => {
    const tags = new Set()
    expenditures.value.forEach(item => {
        if (item.tags) {
            tags.add(item.tags)
        }
    })
    return Array.from(tags).filter(Boolean)
  })

  // データ取得
  const fetchExpenditures = async () => {
    loading.value = true
    try {
        // apiClient経由にすることで自動的にAuthorizationヘッダーが付与されます
        expenditures.value = await apiClient.getExpenditures()
    } catch (e) {
        console.error("Fetch expenditures error", e)
    } finally {
        loading.value = false
    }
  }

  // 追加
  const add = async (data) => {
    try {
        await apiClient.addExpenditure(data)
        await fetchExpenditures()
    } catch (e) {
        console.error("Add expenditure error", e)
        throw e
    }
  }

  // 更新
  const update = async (id, data) => {
    try {
        await apiClient.updateExpenditure(id, data)
        await fetchExpenditures()
    } catch (e) {
        console.error("Update expenditure error", e)
        throw e
    }
  }

  // 削除
  const remove = async (id) => {
    try {
        await apiClient.deleteExpenditure(id)
        await fetchExpenditures()
    } catch (e) {
        console.error("Delete expenditure error", e)
        throw e
    }
  }

  return { expenditures, loading, allTags, fetchExpenditures, add, update, remove }
})
