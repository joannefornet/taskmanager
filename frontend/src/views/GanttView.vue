<template>
  <div>
    <h2>ガントチャート</h2>
    <div class="my-3">
        </div>
    <GanttChart 
        :tasks="taskStore.filteredTasks" 
        :links="taskStore.links"
        @task-selected="handleTaskSelect"
    />
  </div>
</template>

<script setup>
import GanttChart from '@/components/Gantt/GanttChart.vue'
import { useTaskStore } from '@/stores/taskStore'

const taskStore = useTaskStore()

const handleTaskSelect = (id) => {
    const task = taskStore.tasks.find(t => t.id == id)
    if(task) taskStore.openModal(task)
}
</script>
