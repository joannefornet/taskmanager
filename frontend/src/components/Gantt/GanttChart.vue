<template>
  <div class="d-flex flex-column h-100 w-100">
    <div class="mb-2 d-flex justify-content-end gap-2 flex-shrink-0">
        <div class="btn-group btn-group-sm" role="group">
            <button type="button" class="btn btn-outline-secondary" :class="{active: currentScale === 'day'}" @click="setScale('day')">Day</button>
            <button type="button" class="btn btn-outline-secondary" :class="{active: currentScale === 'week'}" @click="setScale('week')">Week</button>
            <button type="button" class="btn btn-outline-secondary" :class="{active: currentScale === 'month'}" @click="setScale('month')">Month</button>
            <button type="button" class="btn btn-outline-secondary" :class="{active: currentScale === 'year'}" @click="setScale('year')">Year</button>
        </div>
    </div>
    
    <div ref="ganttContainer" class="flex-grow-1 w-100 border position-relative" style="min-height: 0;"></div>
  </div>
</template>

<script setup>
import { onMounted, ref, watch, onUnmounted } from 'vue'
import { gantt } from 'dhtmlx-gantt'
import 'dhtmlx-gantt/codebase/dhtmlxgantt.css'

const props = defineProps(['tasks', 'links'])
const emit = defineEmits(['task-selected'])
const ganttContainer = ref(null)
const currentScale = ref('week')

const configureGantt = () => {
    gantt.config.autosize = false;
    
    gantt.config.layout = {
        css: "gantt_container",
        rows: [
            {
                cols: [
                    {view: "grid", scrollX: "scrollHor", scrollY: "scrollVer"},
                    {resizer: true, width: 1},
                    {view: "timeline", scrollX: "scrollHor", scrollY: "scrollVer"},
                    {view: "scrollbar", id: "scrollVer", group:"vertical"}
                ]
            },
            {view: "scrollbar", id: "scrollHor", group:"horizontal"}
        ]
    };

    gantt.config.columns = [
        { name: "text", label: "タスク名", tree: true, width: '*', resize: true },
        { name: "start_date", label: "開始日", align: "center", width: 90 },
        { name: "duration", label: "期間", align: "center", width: 60 },
    ];
    gantt.config.date_format = "%Y-%m-%d";
    
    const zoomConfig = {
        levels: [
            { name: "day", scale_height: 27, min_column_width: 80, scales: [{ unit: "day", step: 1, format: "%d %M" }] },
            { name: "week", scale_height: 50, min_column_width: 50, scales: [{ unit: "week", step: 1, format: function (date) {
                var dateToStr = gantt.date.date_to_str("%d %M");
                var endDate = gantt.date.add(date, -6, "day");
                var weekNum = gantt.date.date_to_str("%W")(date);
                return "#" + weekNum + ", " + dateToStr(date) + " - " + dateToStr(endDate);
            }}, { unit: "day", step: 1, format: "%j %D" }] },
            { name: "month", scale_height: 50, min_column_width: 120, scales:[{unit: "month", format: "%F, %Y"}, {unit: "week", format: "Week #%W"}] },
            { name: "year", scale_height: 50, min_column_width: 30, scales:[{unit: "year", step: 1, format: "%Y"}, {unit: "month", format: "%M"}] }
        ]
    };

    gantt.ext.zoom.init(zoomConfig);
    gantt.ext.zoom.setLevel("week");
    gantt.init(ganttContainer.value);
    
    gantt.attachEvent("onTaskClick", (id) => {
        emit('task-selected', id);
        return true;
    });
}

const setScale = (level) => {
    currentScale.value = level;
    gantt.ext.zoom.setLevel(level);
}

// 修正: データを安全にパースする関数
const parseTasks = (rawTasks) => {
    return rawTasks
        .map(t => {
            // start_date が空文字や無効な場合は null にする
            let startDate = null;
            if (t.start_date) {
                const d = new Date(t.start_date);
                if (!isNaN(d.getTime())) {
                    startDate = d;
                }
            }
            return {
                ...t,
                start_date: startDate,
                // duration も数値であることを保証
                duration: t.duration ? Number(t.duration) : 1
            };
        })
        // start_date が null (Invalid Date含む) のタスクは Gantt に表示させない
        // これにより calculateEndDate エラーを回避
        .filter(t => t.start_date !== null);
}

onMounted(() => {
    configureGantt()
    if (props.tasks.length > 0) {
        gantt.parse({ data: parseTasks(props.tasks), links: props.links })
    }
})

watch(() => [props.tasks, props.links], () => {
    gantt.clearAll()
    gantt.parse({ data: parseTasks(props.tasks), links: props.links })
}, { deep: true })

onUnmounted(() => {
    gantt.clearAll()
})
</script>
