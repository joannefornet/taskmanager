<template>
  <div class="stock-glass-card p-3 h-100 d-flex gap-3 text-white">
    <div class="chart-container flex-grow-1 d-flex flex-column" style="min-width: 0;">
      <div class="stock-info-header mb-2" v-if="selectedStock && selectedStock.price">
        <div class="d-flex align-items-center gap-2">
          <span class="live-badge">LIVE</span>
          <h4 class="m-0 fw-bold title-neon">{{ selectedStock.name || selectedStock.symbol }}</h4>
        </div>
        <div class="d-flex align-items-baseline gap-3">
          <div class="main-price">
            {{ formatCurrency(selectedStock.price, selectedStock.symbol) }}
          </div>
          <div class="price-diff" :class="selectedStock.change >= 0 ? 'up' : 'down'">
            <i :data-lucide="selectedStock.change >= 0 ? 'trending-up' : 'trending-down'" class="icon-xs"></i>
            {{ selectedStock.change >= 0 ? '+' : '' }}{{ selectedStock.change.toLocaleString() }}
            ({{ selectedStock.change_percent.toFixed(2) }}%)
          </div>
        </div>
      </div>

      <div class="d-flex justify-content-end mb-2">
        <div class="period-tabs">
          <button v-for="p in periods" :key="p.v" 
                  class="p-tab" :class="{ active: currentPeriod === p.v }"
                  @click="changePeriod(p.v)">{{ p.l }}</button>
        </div>
      </div>
      
      <div class="chart-body flex-grow-1">
        <canvas ref="canvasRef"></canvas>
      </div>
    </div>

    <div class="stock-sidebar border-start border-white border-opacity-10 ps-3" style="width: 220px;">
      <div class="d-flex justify-content-between align-items-center mb-3">
        <span class="label-sidebar">WATCHLIST</span>
        <button class="add-btn" @click="addStockPrompt"><i data-lucide="plus" class="icon-sm"></i></button>
      </div>

      <div class="list-wrapper custom-scrollbar">
        <div v-for="s in stockList" :key="s.symbol" 
             class="stock-item" :class="{ selected: selectedSymbol === s.symbol }"
             @click="selectStock(s)">
          <div class="d-flex justify-content-between x-small fw-bold mb-1">
            <span class="text-truncate" style="max-width: 80px;">{{ s.symbol }}</span>
            <span :class="s.change >= 0 ? 'text-success' : 'text-danger'">
              {{ s.change_percent.toFixed(1) }}%
            </span>
          </div>
          <div class="text-end fw-bold">{{ formatCurrency(s.price, s.symbol) }}</div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, nextTick } from 'vue';
import { apiClient } from '@/api';
import Chart from 'chart.js/auto';

const canvasRef = ref(null);
let chartInstance = null;

const periods = [{l:'1M', v:'1mo'}, {l:'6M', v:'6mo'}, {l:'1Y', v:'1y'}];
const currentPeriod = ref('1mo');
const selectedSymbol = ref('^N225');
const selectedStock = ref(null);
const stockList = ref([]);
const symbols = ref(['^N225', '7203.T', '8473.T', 'AAPL', 'BTC-JPY']);

/** 通貨フォーマット (円/$を自動判定) */
const formatCurrency = (val, sym) => {
  if (val === undefined || val === null) return '--';
  const isUS = sym && !sym.includes('.T') && !sym.includes('^') && !sym.includes('-JPY');
  return isUS ? `$${val.toLocaleString()}` : `${val.toLocaleString()}円`;
};

const selectStock = (s) => {
  selectedSymbol.value = s.symbol;
  selectedStock.value = s;
  renderChart();
};

const changePeriod = (v) => {
  currentPeriod.value = v;
  renderChart();
};

const addStockPrompt = async () => {
  const code = prompt("銘柄コードを入力してください (例: 9984.T, TSLA):");
  if (code) {
    symbols.value.push(code.toUpperCase());
    await fetchStocks();
  }
};

const fetchStocks = async () => {
  try {
    const data = await apiClient.getStockList(symbols.value);
    if (data && data.length > 0) {
      stockList.value = data;
      // 現在の選択がリストにあるか確認、なければ1番目を選択
      const found = data.find(s => s.symbol === selectedSymbol.value);
      selectedStock.value = found || data[0];
      selectedSymbol.value = selectedStock.value.symbol;
    }
    await renderChart();
    nextTick(() => { if (window.lucide) lucide.createIcons(); });
  } catch (e) { console.error("Stocks fetch error", e); }
};

const renderChart = async () => {
  if (!canvasRef.value) return;
  try {
    const data = await apiClient.getStockHistory(selectedSymbol.value, currentPeriod.value);
    if (chartInstance) chartInstance.destroy();

    chartInstance = new Chart(canvasRef.value, {
      type: 'line',
      data: {
        labels: data.labels,
        datasets: [{
          data: data.values,
          borderColor: '#4db6ac',
          borderWidth: 2,
          pointRadius: 0,
          fill: true,
          backgroundColor: 'rgba(77, 182, 172, 0.1)',
          tension: 0.3
        }]
      },
      options: {
        responsive: true, maintainAspectRatio: false,
        plugins: { legend: { display: false } },
        scales: {
          x: { display: false },
          y: { 
            grid: { color: 'rgba(255,255,255,0.05)' },
            ticks: { 
              color: '#ffffff', // 縦軸の文字色を白に固定
              font: { size: 10 },
              callback: (v) => v.toLocaleString()
            }
          }
        }
      }
    });
  } catch (e) { console.error("Chart error", e); }
};

onMounted(fetchStocks);
</script>

<style scoped>
.stock-glass-card {
  background: rgba(25, 30, 45, 0.8);
  backdrop-filter: blur(25px);
  border: 1px solid rgba(255, 255, 255, 0.1);
  border-radius: 28px;
}

/* ヘッダー */
.live-badge {
  font-size: 0.6rem; background: #ff5252; color: white;
  padding: 1px 6px; border-radius: 4px; font-weight: 900;
}
.title-neon { letter-spacing: 1px; color: #fff; }
.main-price { font-family: 'Orbitron', sans-serif; font-size: 2.2rem; font-weight: 700; color: #fff; }
.price-diff { font-weight: bold; font-size: 0.9rem; }
.price-diff.up { color: #00e676; }
.price-diff.down { color: #ff5252; }

/* 期間タブ */
.period-tabs { background: rgba(0,0,0,0.2); border-radius: 8px; padding: 2px; }
.p-tab { 
  background: none; border: none; color: #fff; opacity: 0.5;
  font-size: 0.7rem; padding: 2px 8px; transition: 0.2s;
}
.p-tab.active { opacity: 1; background: rgba(255,255,255,0.1); border-radius: 6px; }

/* グラフエリア */
.chart-body { height: 180px; position: relative; }

/* サイドバー */
.label-sidebar { font-size: 0.7rem; font-weight: bold; opacity: 0.4; letter-spacing: 2px; }
.list-wrapper { overflow-y: auto; max-height: 250px; flex-grow: 1; }
.stock-item {
  background: rgba(255, 255, 255, 0.03); border: 1px solid rgba(255, 255, 255, 0.05);
  padding: 10px; border-radius: 12px; margin-bottom: 8px; cursor: pointer; transition: 0.2s;
}
.stock-item:hover { background: rgba(255, 255, 255, 0.08); }
.stock-item.selected { border-color: #4db6ac; background: rgba(77, 182, 172, 0.1); }

/* 共通 */
.add-btn { background: none; border: none; color: #fff; opacity: 0.5; }
.add-btn:hover { opacity: 1; }
.x-small { font-size: 0.65rem; }
.icon-xs { width: 14px; height: 14px; }
.icon-sm { width: 18px; height: 18px; }
.custom-scrollbar::-webkit-scrollbar { width: 4px; }
.custom-scrollbar::-webkit-scrollbar-thumb { background-color: rgba(255,255,255,0.1); border-radius: 10px; }
</style>
