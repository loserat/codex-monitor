import { useEffect, useRef } from 'react'
import { tr } from './i18n'
import { motionAllowed } from './motion'
import { type N, day, hour, shortDate, fields, money, fmt, preciseMoment } from './data'
import { init, use } from 'echarts/core'
import { LineChart, BarChart } from 'echarts/charts'
import { GridComponent, TooltipComponent } from 'echarts/components'
import { SVGRenderer } from 'echarts/renderers'
use([LineChart, BarChart, GridComponent, TooltipComponent, SVGRenderer])
export default function ChartSeries({
  values,
  unit = 'Tokens',
  color = '--signal',
  bars = false,
  timestamps,
}: {
  timestamps?: number[]
  values: [string, N][]
  unit?: string
  color?: string
  bars?: boolean
}) {
  const ref = useRef<HTMLDivElement>(null)
  const instance = useRef<ReturnType<typeof init> | null>(null)
  const points = JSON.stringify([values, timestamps])
  useEffect(() => {
    const el = ref.current
    if (!el) return
    const chart = init(el, null, { renderer: 'svg' })
    instance.current = chart
    const resize = new ResizeObserver(() => {
      if (el.clientWidth !== chart.getWidth() || el.clientHeight !== chart.getHeight()) chart.resize()
    })
    resize.observe(el)
    return () => {
      resize.disconnect()
      chart.dispose()
      instance.current = null
    }
  }, [])
  useEffect(() => {
    const chart = instance.current
    if (!chart) return
    const draw = () => {
      const css = getComputedStyle(document.body)
      const muted = css.getPropertyValue('--muted')
      const seriesColor = css.getPropertyValue(color).trim()
      // ECharts gradients need a concrete color, including when CSS minifies #rrggbb to #rgb.
      const hex =
        seriesColor.length === 4
          ? '#' +
            seriesColor
              .slice(1)
              .split('')
              .map((v) => v + v)
              .join('')
          : seriesColor
      const currency = unit === fields.eur ? 'EUR' : unit === fields.usd ? 'USD' : null
      chart.setOption({
        animation: motionAllowed() && !document.querySelector('.theme-editor[open]'),
        animationDuration: 640,
        animationDurationUpdate: 360,
        animationEasing: 'cubicOut',
        animationEasingUpdate: 'cubicInOut',
        tooltip: {
          trigger: 'axis',
          confine: true,
          renderMode: 'richText',
          backgroundColor: css.getPropertyValue('--ink'),
          borderWidth: 0,
          textStyle: { color: css.getPropertyValue('--surface') },
          valueFormatter: (v: N) => (currency ? money(v, currency) : fmt(v)),
          axisPointer: {
            label: {
              formatter: (p: { value: string | number }) =>
                timestamps ? preciseMoment(+p.value / 1000) : String(p.value),
            },
          },
        },
        grid: { left: 4, right: 16, top: 14, bottom: 9, containLabel: true },
        xAxis: {
          type: timestamps ? 'time' : 'category',
          data: timestamps ? undefined : values.map((p) => p[0]),
          boundaryGap: timestamps ? ['0%', '0%'] : bars,
          axisLabel: {
            color: muted,
            hideOverlap: true,
            margin: 15,
            ...(timestamps
              ? {
                  formatter: (t: number) =>
                    timestamps.at(-1)! - timestamps[0] < 86400000 ? hour(t / 1000) : shortDate(day(t / 1000)),
                }
              : {}),
          },
          axisTick: { show: false },
          axisLine: { show: false },
        },
        yAxis: {
          type: 'value',
          max: timestamps ? 100 : undefined,
          splitNumber: 4,
          axisLabel: {
            color: muted,
            formatter: (v: number) => (currency ? money(v, currency) : fmt(v, true)),
          },
          splitLine: { lineStyle: { color: css.getPropertyValue('--line'), type: 'dashed' } },
        },
        series: [
          {
            name: unit,
            type: bars ? 'bar' : 'line',
            data: values.map((p, i) => (timestamps ? [timestamps[i], p[1]] : p[1])),
            barMaxWidth: 36,
            showAllSymbol: values.length < 35,
            showSymbol: values.length < 35 || values.some((v) => v[1] == null),
            symbol: 'circle',
            symbolSize: 6,
            smooth: timestamps ? false : 0.22,
            smoothMonotone: 'x',
            lineStyle: { width: 3 },
            itemStyle: { color: seriesColor, borderRadius: [5, 5, 0, 0] },
            areaStyle: {
              color: {
                type: 'linear',
                x: 0,
                y: 0,
                x2: 0,
                y2: 1,
                colorStops: [
                  { offset: 0, color: hex + '5a' },
                  { offset: 1, color: hex + '04' },
                ],
              },
            },
          },
        ],
      })
    }
    draw()
    const observer = new MutationObserver(draw)
    observer.observe(document.documentElement, {
      attributeFilter: ['data-tone', 'data-palette', 'data-motion', 'style'],
    })
    const motion = matchMedia('(prefers-reduced-motion: reduce)')
    motion.addEventListener('change', draw)
    return () => {
      motion.removeEventListener('change', draw)
      observer.disconnect()
    }
  }, [points, color, unit, bars])
  return (
    <div
      ref={ref}
      className="chart"
      role="img"
      aria-label={unit + tr(' im Zeitverlauf, ') + values.length + tr(' Messpunkte')}
    />
  )
}
