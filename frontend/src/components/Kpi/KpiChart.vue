<template>
  <div style="position: relative; height: 100%; width: 100%;">
    <canvas ref="canvas"></canvas>
  </div>
</template>

<script setup>
import { onMounted, ref, watch, onUnmounted, toRaw } from 'vue'
import Chart from 'chart.js/auto'

const props = defineProps(['type', 'data', 'options'])
const emit = defineEmits(['chart-click'])
const canvas = ref(null)
let chartInstance = null

// チャートを初期化（初回のみ）
const renderChart = () => {
    if (chartInstance) {
        chartInstance.destroy()
        chartInstance = null
    }
    if (!canvas.value) return

    // VueのReactive Proxyを解除して生のオブジェクトを渡す（Chart.jsとの互換性向上）
    const ctx = canvas.value.getContext('2d')
    const chartData = toRaw(props.data)
    const chartOptions = toRaw(props.options)

    chartInstance = new Chart(ctx, {
        type: props.type,
        data: chartData,
        options: {
            ...chartOptions,
            onClick: (e, elements, chart) => {
                if (elements.length > 0) {
                    emit('chart-click', { event: e, elements, chart })
                }
            }
        }
    })
}

// 既存のチャートを更新（アニメーション用）
const updateChart = () => {
    if (!chartInstance) return;

    // タイプが変わった場合は作り直し
    if (chartInstance.config.type !== props.type) {
        renderChart();
        return;
    }

    // データとオプションを更新
    chartInstance.data = toRaw(props.data);
    
    // オプション（タイトルなど）の更新
    // 既存のオプション設定を保持しつつ、新しいプロパティで上書き
    Object.assign(chartInstance.options, toRaw(props.options));
    
    // イベントハンドラの再設定
    chartInstance.options.onClick = (e, elements, chart) => {
        if (elements.length > 0) {
            emit('chart-click', { event: e, elements, chart })
        }
    };

    // Chart.jsに更新を通知（これでアニメーションが動きます）
    chartInstance.update();
}

onMounted(renderChart)

// データやオプションの変更を監視
watch(() => [props.data, props.options], () => {
    if (chartInstance) {
        updateChart()
    } else {
        renderChart()
    }
}, { deep: true })

onUnmounted(() => {
    if (chartInstance) chartInstance.destroy()
})
</script>
