# RetailInsight 答辩演示路径（约 15 分钟）
# Windows PowerShell

Write-Host "=== RetailInsight 答辩演示脚本 ===" -ForegroundColor Green
Write-Host ""
Write-Host "1. 启动后端: cd backend; python -m app.scripts.run_server"
Write-Host "2. 启动前端: cd frontend; npm run dev"
Write-Host "3. 登录系统 (http://localhost:5174)"
Write-Host "4. 上传 Superstore CSV 或选择已有数据集"
Write-Host "5. 数据质量 -> 查看评分与 Isolation Forest 异常列"
Write-Host "6. 数据清洗 -> 执行流水线 -> 去统计分析"
Write-Host "7. 机器学习 -> 三类场景各运行一次"
Write-Host "8. 可视化 -> 选择地区销售模板 -> 保存图表"
Write-Host "9. 导出中心 -> 生成 HTML/PDF 报告 + ML Excel + 图表 PNG"
Write-Host "10. 历史记录 -> 筛选导出/清洗日志"
Write-Host ""
Write-Host "冒烟验证: python scripts/verify_stage4.py"
