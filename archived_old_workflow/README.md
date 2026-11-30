# 舊流程檔案歸檔說明

## 歸檔日期
2025-10-05

## 歸檔原因
這些檔案屬於舊的**靜態表單工作流程**，在新的 **Web-Based 工作流程**中已經被取代，不再需要。

## 歸檔檔案清單

### 1. form_generator.py (19 KB)
- **舊用途：** 生成靜態 HTML 評分表單檔案
- **被取代：** `web_server.py` - 動態生成表單
- **舊流程位置：** 階段 2 - 表單生成
- **新流程：** 不需要（Web Server 動態渲染）

### 2. form_simulator.py (11 KB)  
- **舊用途：** 模擬填寫表單，產生測試數據
- **被取代：** 學生透過瀏覽器真實填寫
- **舊流程位置：** 階段 3 - 表單模擬
- **新流程：** 不需要（真實評分，不需要模擬）

### 3. result_collector_simple.py (18 KB)
- **舊用途：** 從靜態 HTML 表單收集結果
- **被取代：** `result_collector_web.py` - 從資料庫收集結果
- **舊流程位置：** 階段 4 - 結果收集
- **新流程：** 使用 `result_collector_web.py`

## 舊流程 vs 新流程對比

### 舊流程（靜態表單）
```
1. 生成靜態 HTML 表單 (form_generator.py)
   ↓
2. 手動或模擬填寫表單 (form_simulator.py)
   ↓
3. 從 HTML 檔案收集結果 (result_collector_simple.py)
```

### 新流程（Web-Based）
```
1. 生成 Token (token_generator.py)
   ↓
2. 初始化資料庫 (db_manager.py)
   ↓
3. 啟動 Web Server (web_server.py)
   ↓
4. 學生瀏覽器填寫 → 直接存入資料庫
   ↓
5. 從資料庫收集結果 (result_collector_web.py)
```

## 新流程優勢

✅ **即時性：** 評分立即儲存至資料庫  
✅ **可追蹤：** 完整的提交日誌和時間戳  
✅ **易管理：** 管理儀表板即時監控進度  
✅ **安全性：** Token 驗證 + 一次性使用  
✅ **匿名性：** 評分者不知道被評分對象  
✅ **可擴展：** 易於添加新功能（如評論、附件等）

## 如何還原（如需要）

如果需要使用舊流程，可以將檔案複製回去：

```bash
cd /home/sophia_liang/decentralized-midterm-peer-evaluation
cp archived_old_workflow/*.py peer_evaluation/
```

## 相關工作流程目錄也可刪除

以下目錄也是舊流程的產物，可以考慮刪除：

- `workflow_results/2_form_generation/` - 靜態表單檔案
- `workflow_results/3_form_simulation/` - 模擬填寫結果

## 維護者
Sophia Liang

## 參考文件
- `WORKFLOW_GUIDE.md` - 新流程完整指南
- `WEB_IMPLEMENTATION_PLAN.md` - Web 系統實作計畫
