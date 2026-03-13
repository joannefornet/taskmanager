<template>
  <div class="h-100 d-flex flex-column p-3">
    <div class="calc-display mb-3 text-end p-2 rounded text-white bg-dark">
      <div class="calc-history text-muted small">{{ history }}</div>
      <div class="calc-current fs-2 fw-bold text-truncate">{{ current || '0' }}</div>
    </div>
    
    <div class="calc-keys flex-grow-1">
      <button class="btn btn-secondary" @click="clear">C</button>
      <button class="btn btn-secondary" @click="toggleSign">+/-</button>
      <button class="btn btn-secondary" @click="percent">%</button>
      <button class="btn btn-warning text-white" @click="appendOperator('/')">÷</button>
      
      <button class="btn btn-dark-custom" @click="appendNumber('7')">7</button>
      <button class="btn btn-dark-custom" @click="appendNumber('8')">8</button>
      <button class="btn btn-dark-custom" @click="appendNumber('9')">9</button>
      <button class="btn btn-warning text-white" @click="appendOperator('*')">×</button>
      
      <button class="btn btn-dark-custom" @click="appendNumber('4')">4</button>
      <button class="btn btn-dark-custom" @click="appendNumber('5')">5</button>
      <button class="btn btn-dark-custom" @click="appendNumber('6')">6</button>
      <button class="btn btn-warning text-white" @click="appendOperator('-')">-</button>
      
      <button class="btn btn-dark-custom" @click="appendNumber('1')">1</button>
      <button class="btn btn-dark-custom" @click="appendNumber('2')">2</button>
      <button class="btn btn-dark-custom" @click="appendNumber('3')">3</button>
      <button class="btn btn-warning text-white" @click="appendOperator('+')">+</button>
      
      <button class="btn btn-dark-custom col-span-2" @click="appendNumber('0')">0</button>
      <button class="btn btn-dark-custom" @click="appendDot">.</button>
      <button class="btn btn-success" @click="calculate">=</button>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'

const current = ref('')
const history = ref('')
const previous = ref(null)
const operator = ref(null)
const operatorClicked = ref(false)

const appendNumber = (num) => {
  if (operatorClicked.value) {
    current.value = ''
    operatorClicked.value = false
  }
  if (current.value.length > 12) return
  current.value = current.value === '0' ? num : current.value + num
}

const appendDot = () => {
  if (operatorClicked.value) {
    current.value = '0.'
    operatorClicked.value = false
  } else if (!current.value.includes('.')) {
    current.value += '.'
  }
}

const clear = () => {
  current.value = ''
  history.value = ''
  previous.value = null
  operator.value = null
  operatorClicked.value = false
}

const toggleSign = () => {
  if (!current.value) return
  current.value = current.value.startsWith('-') ? current.value.slice(1) : '-' + current.value
}

const percent = () => {
  if (!current.value) return
  current.value = String(parseFloat(current.value) / 100)
}

const appendOperator = (op) => {
  if (operator.value && !operatorClicked.value) {
    calculate()
  }
  previous.value = current.value
  operator.value = op
  operatorClicked.value = true
  history.value = `${previous.value} ${op === '*' ? '×' : op === '/' ? '÷' : op}`
}

const calculate = () => {
  if (!operator.value || !previous.value) return
  
  const a = parseFloat(previous.value)
  const b = parseFloat(current.value)
  let result = 0
  
  switch (operator.value) {
    case '+': result = a + b; break;
    case '-': result = a - b; break;
    case '*': result = a * b; break;
    case '/': result = b !== 0 ? a / b : 'Error'; break;
  }
  
  // 丸め処理 (簡易)
  if (typeof result === 'number') {
      result = Math.round(result * 1000000000) / 1000000000
  }
  
  current.value = String(result)
  history.value = ''
  previous.value = null
  operator.value = null
  operatorClicked.value = false
}
</script>

<style scoped>
.calc-keys {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 8px;
}
.btn { font-weight: bold; font-size: 1.1rem; border-radius: 8px; }
.btn-dark-custom { background-color: #4a5568; color: white; border: none; }
.btn-dark-custom:hover { background-color: #2d3748; color: white; }
.col-span-2 { grid-column: span 2; }
.calc-display { min-height: 80px; display: flex; flex-direction: column; justify-content: flex-end; }
</style>
