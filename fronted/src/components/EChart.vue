<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, shallowRef, watch } from 'vue'
import * as echarts from 'echarts'

const props = withDefaults(
  defineProps<{
    option: echarts.EChartsCoreOption
    use?: Parameters<typeof echarts.use>[0] | Parameters<typeof echarts.use>[0][]
    theme?: string | object
  }>(),
  { use: () => [] },
)

const emit = defineEmits<{
  (e: 'click', p: unknown): void
  (e: 'ready', chart: echarts.EChartsType): void
}>()

const el = ref<HTMLDivElement>()
const chart = shallowRef<echarts.EChartsType | null>(null)
let ro: ResizeObserver | null = null
let timer: number | undefined

defineExpose({ chart })

function render() {
  if (!chart.value) return
  chart.value.setOption(props.option, { notMerge: true, lazyUpdate: true })
}

onMounted(() => {
  if (props.use) echarts.use(props.use as Parameters<typeof echarts.use>[0])
  chart.value = echarts.init(el.value!, props.theme)
  chart.value.on('click', (p) => emit('click', p))
  render()
  emit('ready', chart.value)
  ro = new ResizeObserver(() => {
    window.clearTimeout(timer)
    timer = window.setTimeout(() => chart.value?.resize(), 80)
  })
  ro.observe(el.value!)
})

onBeforeUnmount(() => {
  window.clearTimeout(timer)
  ro?.disconnect()
  chart.value?.dispose()
  chart.value = null
})

watch(() => props.option, render, { deep: true })
</script>

<template>
  <div ref="el" class="chart-root" />
</template>

<style scoped>
.chart-root {
  width: 100%;
  height: 100%;
  min-height: 0;
}
</style>
