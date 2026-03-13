<template>
  <div class="weather-glass-card p-3 h-100 d-flex flex-column text-white">
    <div class="d-flex align-items-center mb-1 overflow-hidden">
      <div class="city-info flex-shrink-0">
        <h2 class="city-name m-0 fw-bold clickable-text" @click="openCityModal">
          {{ cityName }}
        </h2>
        <div class="date-display x-small opacity-75 fw-light">{{ todayStr }}</div>
      </div>

      <div class="ticker-container ms-3 flex-grow-1">
        <div class="ticker-wrapper">
          <div class="ticker-text">
            【気象概況】{{ currentFullDetail }} ーーー 
          </div>
        </div>
      </div>
    </div>

    <div class="row g-0 flex-grow-1 align-items-center">
      <div class="col-7 d-flex align-items-center justify-content-start gap-2">
        <div class="main-temp-display">
          <div class="d-flex align-items-start">
            <i data-lucide="thermometer" class="icon-thermometer me-1"></i>
            <div class="temp-val">{{ currentTemp }}<span class="unit">°</span></div>
            <div class="current-pop-side ms-2 mt-3 d-flex align-items-center">
              <i data-lucide="droplets" class="icon-xxs text-info-light"></i>
              <span class="ms-1 fw-bold">{{ todayStats.pop }}%</span>
            </div>
          </div>
          <div class="max-min-group d-flex gap-3 ps-4 mt-n2">
            <span class="text-danger-light"><i data-lucide="arrow-up" class="icon-xs"></i>{{ todayStats.max }}°</span>
            <span class="text-info-light"><i data-lucide="arrow-down" class="icon-xs"></i>{{ todayStats.min }}°</span>
          </div>
        </div>
        <div class="main-visual text-center ms-2">
          <i :data-lucide="currentIcon" class="icon-hero"></i>
        </div>
      </div>

      <div class="col-5 border-start border-white border-opacity-10 ps-2">
        <div class="hourly-grid">
          <div v-for="(h, i) in hourlyForecast" :key="i" class="hourly-box">
            <span class="h-time">{{ h.time }}</span>
            <i :data-lucide="h.icon" class="icon-xs my-1"></i>
            <span class="h-pop text-info-light">{{ h.pop }}%</span>
          </div>
        </div>
      </div>
    </div>

    <div class="weekly-forecast-row d-flex justify-content-between border-top border-white border-opacity-10 pt-2 mt-1">
      <div v-for="(w, i) in weeklyList" :key="i" class="weekly-item">
        <div class="w-day x-small opacity-50">{{ w.day }}</div>
        <i :data-lucide="w.icon" class="w-icon my-1"></i>
        <div class="w-temp">
          <span class="w-max">{{ w.max }}°</span>
          <span class="w-min opacity-50">{{ w.min }}°</span>
        </div>
        <div class="w-pop text-info-light">
          <i data-lucide="droplets" class="icon-xxs"></i>{{ w.pop }}%
        </div>
      </div>
    </div>

    <Teleport to="body">
      <div v-if="showModal" class="city-modal-overlay" @click.self="showModal = false">
        <div class="city-modal-content animate-in">
          <div class="d-flex justify-content-between align-items-center mb-3 border-bottom border-white border-opacity-10 pb-2">
            <h5 class="m-0 fw-bold">地域を選択</h5>
            <button class="btn-close btn-close-white" @click="showModal = false"></button>
          </div>
          <div class="city-scroll-area custom-scrollbar">
            <div v-for="(regions, pref) in JMA_AREAS" :key="pref" class="mb-3">
              <div class="pref-label small fw-bold text-info-light mb-2">{{ pref }}</div>
              <div class="d-flex flex-wrap gap-2">
                <button v-for="r in regions" :key="r.code" 
                        class="btn btn-sm city-select-btn" 
                        :class="{'active': cityCode === r.code}"
                        @click="updateCity(r.code, r.name)">
                  {{ r.name }}
                </button>
              </div>
            </div>
          </div>
          <div class="mt-3 d-flex justify-content-between align-items-center">
            <small class="text-white-50">※気象庁の主要予報区を表示しています</small>
            <button class="btn btn-primary btn-sm rounded-pill px-4" @click="saveDefaultCity">
              保存してデフォルトにする
            </button>
          </div>
        </div>
      </div>
    </Teleport>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, nextTick } from 'vue';
import { apiClient } from '@/api';

const JMA_AREAS = {
  "北海道": [{ name: "札幌", code: "016000" }, { name: "函館", code: "017000" }],
  "東北": [{ name: "青森", code: "020000" }, { name: "仙台", code: "040000" }, { name: "福島", code: "070000" }],
  "関東・甲信": [{ name: "さいたま", code: "110000" }, { name: "千葉", code: "120000" }, { name: "東京", code: "130000" }, { name: "横浜", code: "140000" }],
  "北陸・東海": [{ name: "新潟", code: "150000" }, { name: "金沢", code: "170000" }, { name: "静岡", code: "220000" }, { name: "名古屋", code: "230000" }],
  "近畿": [{ name: "京都", code: "260000" }, { name: "大阪", code: "270000" }, { name: "神戸", code: "280000" }],
  "中国・四国": [{ name: "広島", code: "340000" }, { name: "岡山", code: "330000" }, { name: "松山", code: "380000" }, { name: "高知", code: "390000" }],
  "九州・沖縄": [{ name: "福岡", code: "400000" }, { name: "熊本", code: "430000" }, { name: "鹿児島", code: "460100" }, { name: "那覇", code: "471000" }]
};

const cityCode = ref('130000');
const cityName = ref('東京');
const showModal = ref(false);
const todayStr = new Date().toLocaleDateString('ja-JP', { month: '2-digit', day: '2-digit', weekday: 'short' });

const currentTemp = ref('--');
const currentIcon = ref('sun');
const currentFullDetail = ref('情報を取得中...');
const todayStats = reactive({ max: '--', min: '--', pop: '0' });
const hourlyForecast = ref([]);
const weeklyList = ref([]);

const mapIcon = (desc) => {
  if (!desc) return 'cloud';
  if (desc.includes('雨')) return 'cloud-rain';
  if (desc.includes('雪')) return 'cloud-snow';
  if (desc.includes('雷')) return 'cloud-lightning';
  if (desc.includes('曇')) return 'cloud';
  return 'sun';
};

const openCityModal = () => {
  showModal.value = true;
  nextTick(() => { if (window.lucide) lucide.createIcons(); });
};

const updateCity = (code, name) => {
  cityCode.value = code;
  cityName.value = name;
  showModal.value = false;
  fetchData();
};

const saveDefaultCity = async () => {
  try {
    await apiClient.saveToolData('weather_default_code', cityCode.value);
    await apiClient.saveToolData('weather_default_name', cityName.value);
    alert(`${cityName.value} をデフォルトに設定しました`);
  } catch (e) { console.error(e); }
};

const loadDefaultCity = async () => {
  try {
    const savedCode = await apiClient.getToolData('weather_default_code');
    const savedName = await apiClient.getToolData('weather_default_name');
    if (savedCode?.content) cityCode.value = savedCode.content;
    if (savedName?.content) cityName.value = savedName.content;
  } catch (e) { console.error(e); }
};

const fetchData = async () => {
  try {
    const fullData = await apiClient.getWeather(cityCode.value);
    const detail = fullData[0]; 
    const weekly = fullData[1]; 

    const areaDetail = detail.timeSeries[0].areas[0];
    currentIcon.value = mapIcon(areaDetail.weathers[0]);
    
    const temps = detail.timeSeries[2].areas[0].temps;
    currentTemp.value = temps[0] || '--';
    todayStats.max = temps[1] || '--';
    todayStats.min = temps[0] || '--';
    todayStats.pop = detail.timeSeries[1].areas[0].pops[0] || '0';

    const overviewData = await apiClient.getWeatherOverview(cityCode.value);
    const rawText = overviewData.text || '';
    currentFullDetail.value = rawText
        .replace(/[\n\r]+/g, ' ') 
        .replace(/　/g, ' ')
        .replace(/\s+/g, ' ')
        .trim();

    const times = ['18時', '21時', '00時', '03時'];
    hourlyForecast.value = detail.timeSeries[1].areas[0].pops.slice(0, 4).map((pop, idx) => ({
      time: times[idx] || '--',
      pop: pop,
      icon: mapIcon(areaDetail.weathers[idx] || areaDetail.weathers[0])
    }));

    const days = ['明日', '2日', '3日', '4日', '5日', '6日'];
    const weeklyAreas = weekly.timeSeries[0].areas[0];
    const weeklyTemps = weekly.timeSeries[1].areas[0];
    
    weeklyList.value = weeklyAreas.weatherCodes.slice(1, 7).map((code, idx) => ({
      day: days[idx],
      icon: mapIcon(weeklyAreas.weathers ? weeklyAreas.weathers[idx+1] : ''),
      max: weeklyTemps.tempsMax[idx + 1] || '--',
      min: weeklyTemps.tempsMin[idx + 1] || '--',
      pop: weeklyAreas.pops ? weeklyAreas.pops[idx + 1] : '--'
    }));

    nextTick(() => { if (window.lucide) lucide.createIcons(); });
  } catch (e) { console.error("Weather Update Error", e); }
};

onMounted(async () => {
  await loadDefaultCity();
  fetchData();
});
</script>

<style scoped>
.weather-glass-card {
  background: linear-gradient(145deg, rgba(23, 42, 69, 0.9), rgba(41, 128, 185, 0.75));
  backdrop-filter: blur(25px);
  border: 1px solid rgba(255, 255, 255, 0.15);
  border-radius: 28px;
  box-shadow: 0 10px 40px rgba(0,0,0,0.4);
}

/* 電光掲示板（テロップ）のアニメーション修正 */
.ticker-container {
  background: rgba(0, 0, 0, 0.35);
  height: 30px;
  border-radius: 6px;
  overflow: hidden;
  display: flex;
  align-items: center;
  border: 1px solid rgba(129, 212, 250, 0.2);
}
.ticker-wrapper { width: 100%; overflow: hidden; }
.ticker-text {
  display: inline-block;
  white-space: nowrap;
  padding-left: 100%;
  /* 速度を大幅に落とし、移動距離を適正化 */
  animation: ticker 120s linear infinite; 
  color: #e1f5fe;
  font-family: 'Noto Sans JP', sans-serif;
  font-size: 0.8rem;
  font-weight: 500;
  text-shadow: 0 0 6px rgba(129, 212, 250, 0.8);
}
@keyframes ticker { 
  0% { transform: translateX(0); } 
  100% { transform: translateX(-100%); } /* テキストの長さ分だけ移動 */
}

.city-name { letter-spacing: 1px; transition: 0.2s; cursor: pointer; }
.city-name:hover { color: #81d4fa; }

.temp-val {
  font-size: 4.8rem; font-weight: 100;
  font-family: 'Orbitron', sans-serif; line-height: 0.85;
  letter-spacing: -3px; text-shadow: 0 0 20px rgba(255,255,255,0.2);
}
.unit { font-size: 2rem; vertical-align: super; font-weight: 200; opacity: 0.8; }
.icon-thermometer { width: 28px; height: 28px; color: #ff5252; margin-top: 10px; }
.icon-hero { width: 95px; height: 95px; color: #ffca28; filter: drop-shadow(0 0 20px rgba(255,202,40,0.6)); }

.current-pop-side {
  font-size: 0.85rem;
  background: rgba(255, 255, 255, 0.1);
  padding: 2px 8px;
  border-radius: 10px;
}

.hourly-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 6px; }
.hourly-box {
  background: rgba(255, 255, 255, 0.08); padding: 6px 4px;
  border-radius: 12px; display: flex; flex-direction: column; align-items: center;
  border: 1px solid rgba(255,255,255,0.05);
}
.h-time { font-size: 0.65rem; opacity: 0.6; }
.h-pop { font-size: 0.75rem; font-weight: 800; }

.weekly-item { text-align: center; flex: 1; }
.w-day { font-size: 0.7rem; opacity: 0.6; }
.w-icon { width: 26px; height: 26px; }
.w-temp { font-size: 0.8rem; font-weight: bold; }
.w-max { color: #ff8a80; }
.w-pop { font-size: 0.6rem; color: #81d4fa; }

.city-modal-overlay {
  position: fixed; top: 0; left: 0; width: 100vw; height: 100vh;
  background: rgba(0, 0, 0, 0.8); backdrop-filter: blur(10px);
  z-index: 20000; display: flex; align-items: center; justify-content: center;
}
.city-modal-content {
  width: 90%; max-width: 600px; max-height: 85vh;
  background: #121826; padding: 2rem;
  border-radius: 32px; border: 1px solid rgba(255,255,255,0.1);
  display: flex; flex-direction: column;
}
.city-scroll-area { overflow-y: auto; max-height: 450px; }
.city-select-btn {
  background: rgba(255,255,255,0.05); color: white; border: 1px solid rgba(255,255,255,0.1);
  padding: 6px 14px; margin: 4px; border-radius: 12px; font-size: 0.85rem; transition: 0.2s;
}
.city-select-btn.active { background: #0d6efd; color: white; }

.text-info-light { color: #81d4fa; }
.text-danger-light { color: #ff8a80; }
.x-small { font-size: 0.7rem; }
.icon-sm { width: 18px; height: 18px; }
.icon-xs { width: 14px; height: 14px; }
.icon-xxs { width: 12px; height: 12px; }

.custom-scrollbar::-webkit-scrollbar { width: 5px; }
.custom-scrollbar::-webkit-scrollbar-thumb { background-color: rgba(255,255,255,0.1); border-radius: 10px; }
.animate-in { animation: modalIn 0.35s cubic-bezier(0.23, 1, 0.32, 1); }
@keyframes modalIn { from { opacity: 0; transform: scale(0.92) translateY(20px); } to { opacity: 1; transform: scale(1) translateY(0); } }
</style>
