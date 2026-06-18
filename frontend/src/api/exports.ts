import request from './request'
import { TOKEN_KEY } from '@/types/api'
import type { ApiResponse } from '@/types/api'

export interface ExportRecord {
  id: number
  export_type: string
  target_id: number | null
  file_path: string
  created_at: string
}

const EXPORT_TYPE_LABELS: Record<string, string> = {
  html_report: 'HTML 报告',
  pdf_report: 'PDF 报告',
  cleaned_xlsx: '清洗 Excel',
  analysis_excel: 'ML Excel',
  chart_png: '图表 PNG',
}

export function exportTypeLabel(t: string) {
  return EXPORT_TYPE_LABELS[t] || t
}

export function exportOriginalUrl(datasetId: number) {
  return `/api/export/dataset/${datasetId}`
}

export function exportCleanedUrl(datasetId: number) {
  return `/api/export/cleaned/${datasetId}`
}

export function exportCleanedXlsxUrl(datasetId: number) {
  return `/api/export/cleaned/${datasetId}/xlsx`
}

export function exportHtmlReportUrl(datasetId: number) {
  return `/api/export/report/${datasetId}`
}

export function exportPdfReportUrl(datasetId: number) {
  return `/api/export/report/${datasetId}/pdf`
}

export function exportAnalysisUrl(taskId: number) {
  return `/api/export/analysis/${taskId}`
}

export function exportChartUrl(chartId: number) {
  return `/api/export/chart/${chartId}`
}

export function listExportRecords(datasetId?: number) {
  return request.get<ApiResponse<ExportRecord[]>>('/export/records', {
    params: datasetId ? { dataset_id: datasetId } : {},
  })
}

export function downloadWithAuth(url: string, filename?: string) {
  const token = localStorage.getItem(TOKEN_KEY)
  return fetch(url, {
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  })
    .then(async (res) => {
      if (!res.ok) {
        const text = await res.text()
        let msg = '下载失败'
        try {
          const j = JSON.parse(text)
          msg = j.msg || msg
        } catch {
          /* ignore */
        }
        throw new Error(msg)
      }
      return res.blob()
    })
    .then((blob) => {
      const a = document.createElement('a')
      a.href = URL.createObjectURL(blob)
      a.download = filename || 'export'
      a.click()
      URL.revokeObjectURL(a.href)
    })
}
