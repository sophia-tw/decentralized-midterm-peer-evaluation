# 重複提交功能使用說明

## ✅ 已完成的修改

### 修改的檔案清單

1. ✅ `peer_evaluation/stage0_config_web.py` - 新增配置項
2. ✅ `peer_evaluation/stage2_db_manager.py` - 更新驗證邏輯和新增方法
3. ✅ `peer_evaluation/stage3_web_server.py` - 支援重複提交流程
4. ✅ `peer_evaluation/templates/evaluation_form.html` - 前端警告訊息
5. ✅ `peer_evaluation/stage4_result_collector_web.py` - 結果去重處理
6. ✅ `.env.example` - 新增配置範例

## 🎯 新增功能

### 1. 允許重複提交
- 學生可以多次提交同一份評分
- 新的提交會覆蓋舊的評分資料
- 保留提交歷史記錄（日誌）

### 2. 全域開關控制
- `SUBMISSION_OPEN`: 控制系統是否接受提交
- `ALLOW_RESUBMISSION`: 控制是否允許重複提交
- `MAX_SUBMISSION_COUNT`: 限制最大提交次數（0 = 無限制）

### 3. 前端體驗優化
- 顯示重複提交警告訊息
- 標示提交次數
- 調整提交按鈕文字
- 確認對話框提示

### 4. 資料完整性
- 結果收集器自動去重
- 只保留最新的提交記錄
- Vancouver 計算使用正確數據

## 📖 使用方式

### 配置環境變數

編輯 `.env` 檔案（如果不存在，請從 `.env.example` 複製）：

```bash
# 複製範例檔案
cp .env.example .env

# 編輯配置
nano .env
```

設定以下參數：

```bash
# 是否允許重複提交
ALLOW_RESUBMISSION=True

# 提交系統是否開放
SUBMISSION_OPEN=True

# 最大提交次數（0 = 無限制）
MAX_SUBMISSION_COUNT=0
```

### 場景 1：開放重複提交（預設）

```bash
ALLOW_RESUBMISSION=True
SUBMISSION_OPEN=True
MAX_SUBMISSION_COUNT=0
```

**效果**：
- ✅ 學生可以無限次重複提交
- ✅ 每次提交會覆蓋舊資料
- ✅ 系統顯示警告訊息

### 場景 2：限制提交次數

```bash
ALLOW_RESUBMISSION=True
SUBMISSION_OPEN=True
MAX_SUBMISSION_COUNT=3
```

**效果**：
- ✅ 學生最多可以提交 3 次
- ✅ 超過次數後無法再提交
- ✅ 前端顯示剩餘次數

### 場景 3：關閉重複提交

```bash
ALLOW_RESUBMISSION=False
SUBMISSION_OPEN=True
MAX_SUBMISSION_COUNT=0
```

**效果**：
- ❌ 學生只能提交一次
- ❌ 提交後無法修改
- ✅ 回到原本的邏輯

### 場景 4：關閉整個系統

```bash
ALLOW_RESUBMISSION=False
SUBMISSION_OPEN=False
MAX_SUBMISSION_COUNT=0
```

**效果**：
- ❌ 所有提交都被拒絕
- ✅ 顯示「系統已關閉」訊息
- ✅ 用於截止後或維護時

## 🔧 重啟服務

修改 `.env` 後需要重啟 Web 服務：

```bash
# 重啟服務
sudo systemctl restart peereval

# 檢查狀態
sudo systemctl status peereval

# 查看日誌
sudo journalctl -u peereval -f
```

## 🧪 測試功能

運行測試腳本：

```bash
cd /home/sophia_liang/decentralized-midterm-peer-evaluation
python3 test_resubmission.py
```

預期輸出：
```
🧪 重複提交功能測試
═══════════════════════════════════════════════════════════

1️⃣  測試配置讀取
═══════════════════════════════════════════════════════════
ALLOW_RESUBMISSION: True
SUBMISSION_OPEN: True
MAX_SUBMISSION_COUNT: 0
✅ 配置測試通過

...

🎉 所有測試通過！方案 A 實作成功！
```

## 📊 管理操作

### 查看提交統計

```bash
cd peer_evaluation
python3 tool_db_cli.py --stats
```

### 查看某個 Token 的提交歷史

```bash
python3 tool_db_cli.py --logs <token>
```

### 清除某個 Token 的提交記錄

```python
# 在 Python 中執行
from stage2_db_manager import DatabaseManager
db = DatabaseManager()
count = db.delete_submissions_by_token('<token>')
print(f"已刪除 {count} 筆記錄")
```

## 🎓 學生操作流程

### 首次提交

1. 學生點擊 Email 中的評分連結
2. 填寫評分和評語
3. 點擊「✅ 確認提交」
4. 看到成功訊息

### 重複提交（修改評分）

1. 學生再次點擊相同的評分連結
2. 看到**黃色警告框**顯示上次提交時間
3. 填寫新的評分（可以看到之前的評分作為參考）
4. 點擊「🔄 重新提交（覆蓋舊資料）」
5. 確認對話框提示會覆蓋舊資料
6. 看到成功訊息，標示第 N 次提交

### 超過次數限制

如果設定了 `MAX_SUBMISSION_COUNT`：

1. 學生提交達到上限後
2. 再次訪問連結會看到錯誤頁面
3. 顯示「已達提交次數上限」

## 📈 數據處理

### 結果收集

運行結果收集時，系統會自動：

1. ✅ 檢測重複的 `(token, question_id)` 記錄
2. ✅ 保留最新的提交（根據 `submitted_at` 時間）
3. ✅ 過濾舊的記錄
4. ✅ 輸出處理日誌

```bash
./C_run_collect_and_grade.sh
```

輸出範例：
```
📊 開始從資料庫收集評分結果
📝 總提交記錄數: 450
🔄 處理重複提交記錄...
✅ 已過濾 30 筆重複提交記錄
📝 保留有效記錄數: 420
```

### Vancouver 演算法

- ✅ 自動使用去重後的數據
- ✅ 計算結果不受重複提交影響
- ✅ 保證每個評分任務只計算一次

## ⚠️ 注意事項

### 1. 資料覆蓋
- 重複提交會**完全覆蓋**舊資料
- 無法還原之前的評分
- 建議在前端明確警告

### 2. 提交日誌
- 所有提交（包括重複）都會記錄在 `submission_logs` 表
- 可以追蹤提交歷史
- 用於審計和分析

### 3. 效能影響
- 允許無限次提交可能導致資料庫膨脹
- 建議設定合理的 `MAX_SUBMISSION_COUNT`
- 例如：3-5 次

### 4. 截止時間
- Token 過期後無法提交（包括重複提交）
- `SUBMISSION_OPEN=False` 優先於 Token 有效性

### 5. 向後兼容
- ✅ 現有的 Token 和資料不受影響
- ✅ 可以隨時開啟/關閉重複提交功能
- ✅ 不需要修改資料庫結構

## 🔍 故障排除

### 問題 1：配置未生效

**症狀**：修改 `.env` 後仍使用舊設定

**解決**：
```bash
# 確認 .env 檔案存在
ls -la .env

# 重啟服務
sudo systemctl restart peereval

# 檢查日誌
sudo journalctl -u peereval -n 50
```

### 問題 2：重複提交被拒絕

**症狀**：顯示「Token 已被使用，不允許重複提交」

**原因**：`ALLOW_RESUBMISSION=False`

**解決**：
```bash
# 修改 .env
nano .env
# 設定: ALLOW_RESUBMISSION=True

# 重啟服務
sudo systemctl restart peereval
```

### 問題 3：資料重複

**症狀**：結果收集器顯示重複記錄

**說明**：這是正常的，系統會自動過濾

**驗證**：
```bash
python3 test_resubmission.py
```

### 問題 4：系統顯示「已關閉」

**原因**：`SUBMISSION_OPEN=False`

**解決**：
```bash
# 修改 .env
SUBMISSION_OPEN=True

# 重啟服務
sudo systemctl restart peereval
```

## 📚 技術細節

### 新增的資料庫方法

#### `validate_token(token)` - 已修改
- 檢查全域開關 `SUBMISSION_OPEN`
- 檢查重複提交設定 `ALLOW_RESUBMISSION`
- 允許 `submitted` 狀態的 Token

#### `update_token_submission(token, ip, user_agent)` - 新增
- 更新 Token 的提交時間
- 不改變 `is_used` 狀態（仍為 1）
- 記錄最新的 IP 和 User Agent

#### `delete_submissions_by_token(token)` - 新增
- 刪除指定 Token 的所有評分記錄
- 返回刪除的記錄數
- 用於重複提交前清理舊資料

#### `get_submission_count_by_token(token)` - 新增
- 從日誌表計算提交次數
- 統計 `submit` 和 `resubmit` 動作
- 用於檢查是否超過限制

### 日誌記錄

重複提交會記錄特殊的動作類型：

| 動作 | 說明 |
|------|------|
| `view` | 首次查看表單 |
| `review` | 重新查看表單（已提交過）|
| `submit` | 首次提交 |
| `resubmit` | 重複提交 |
| `error` | 提交錯誤 |

## 📞 支援

如有問題，請聯繫：
- GitHub Issues: https://github.com/Showyuan/decentralized-midterm-peer-evaluation/issues
- Email: 助教信箱

---

**文件版本**: 1.0  
**更新日期**: 2025-10-22  
**實作方案**: A（簡化版）
