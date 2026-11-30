# 允許重複提交功能改動分析

## 📋 需求說明

**目標**：允許學生重複提交評分，但提供管理端開關可以控制是否接受提交。

**現況**：
- Token 提交一次後即標記為 `is_used = 1`
- 再次提交會被拒絕（"Token 已被使用"）

**新功能**：
1. ✅ 允許重複提交（覆蓋舊的評分）
2. ✅ 管理端開關控制是否接受提交
3. ✅ 保留提交歷史記錄（審計追蹤）
4. ✅ 提交狀態改為 `open` / `closed`

---

## 🎯 需要修改的檔案清單

### 1️⃣ **資料庫結構** (必改)
- 📄 `peer_evaluation/stage2_db_manager.py`
- 📄 `peer_evaluation/stage3_db_init.py`

### 2️⃣ **後端邏輯** (必改)
- 📄 `peer_evaluation/stage3_web_server.py`
- 📄 `peer_evaluation/stage0_config_web.py`

### 3️⃣ **前端模板** (建議改)
- 📄 `peer_evaluation/templates/evaluation_form.html`
- 📄 `peer_evaluation/templates/already_submitted.html`

### 4️⃣ **結果收集** (必改)
- 📄 `peer_evaluation/stage4_result_collector_web.py`

### 5️⃣ **管理工具** (建議改)
- 📄 `peer_evaluation/tool_db_cli.py`

---

## 🔧 詳細改動方案

### 📌 方案 A：簡化版（最小改動）

保留 `is_used` 欄位，新增全域開關控制。

#### 1. 配置檔案：`stage0_config_web.py`

```python
class WebConfig:
    # ... 現有配置 ...
    
    # === 提交控制配置 ===
    ALLOW_RESUBMISSION = os.getenv('ALLOW_RESUBMISSION', 'True').lower() == 'true'
    SUBMISSION_OPEN = os.getenv('SUBMISSION_OPEN', 'True').lower() == 'true'  # 全域開關
```

#### 2. 資料庫管理：`stage2_db_manager.py`

```python
# 修改 validate_token() 方法
def validate_token(self, token: str) -> Tuple[bool, Optional[Dict], str]:
    """驗證 Token 是否有效"""
    from stage0_config_web import WebConfig
    
    token_info = self.get_token_info(token)
    
    if not token_info:
        return False, None, "Token 不存在"
    
    # 【新增】檢查全域提交開關
    if not WebConfig.SUBMISSION_OPEN:
        return False, token_info, "評分系統已關閉，不再接受提交"
    
    # 【修改】如果允許重複提交，則跳過 is_used 檢查
    if token_info['is_used'] and not WebConfig.ALLOW_RESUBMISSION:
        return False, token_info, "Token 已被使用，不允許重複提交"
    
    # 檢查狀態
    if token_info['status'] != 'pending' and token_info['status'] != 'submitted':
        return False, token_info, f"Token 狀態異常: {token_info['status']}"
    
    # 檢查是否過期
    expires_at = datetime.fromisoformat(token_info['expires_at'])
    if datetime.now() > expires_at:
        return False, token_info, "Token 已過期"
    
    return True, token_info, ""

# 修改 mark_token_used() 為更新提交時間
def update_token_submission(self, token: str, ip_address: str = None, user_agent: str = None) -> bool:
    """更新 Token 提交資訊"""
    try:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE tokens 
                SET is_used = 1, 
                    status = 'submitted',
                    used_at = ?,
                    ip_address = ?,
                    user_agent = ?
                WHERE token = ?
            """, (datetime.now().isoformat(), ip_address, user_agent, token))
            
            if cursor.rowcount > 0:
                print(f"✅ Token 更新提交時間: {token[:8]}...")
                return True
            else:
                print(f"⚠️  Token 不存在: {token}")
                return False
                
    except Exception as e:
        print(f"❌ Token 更新失敗: {e}")
        return False

# 【新增】刪除舊提交的方法
def delete_submissions_by_token(self, token: str) -> int:
    """刪除指定 Token 的所有提交（用於重新提交）"""
    try:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                DELETE FROM submissions 
                WHERE token = ?
            """, (token,))
            
            deleted_count = cursor.rowcount
            if deleted_count > 0:
                print(f"✅ 刪除了 {deleted_count} 筆舊提交")
            return deleted_count
            
    except Exception as e:
        print(f"❌ 刪除提交失敗: {e}")
        return 0

# 【新增】全域開關控制方法
def set_submission_status(self, is_open: bool) -> bool:
    """設定提交系統開關狀態（寫入配置檔或資料庫）"""
    # 方案 1: 寫入環境變數檔案
    # 方案 2: 新增系統配置表
    pass
```

#### 3. Web 伺服器：`stage3_web_server.py`

```python
# 修改 /evaluate 路由
@app.route('/evaluate')
def evaluation_form():
    """評分表單頁面"""
    token = request.args.get('token')
    
    if not token:
        return jsonify({'error': 'Missing Token'}), 400
    
    try:
        # 驗證 Token
        is_valid, token_info, error_msg = db_manager.validate_token(token)
        
        # 【修改】如果已提交且允許重複提交，顯示提示訊息
        if token_info and token_info.get('is_used') and WebConfig.ALLOW_RESUBMISSION:
            # 加入提示訊息到模板
            resubmission_warning = True
            last_submission = token_info['used_at']
        else:
            resubmission_warning = False
            last_submission = None
        
        # 【移除】不再直接拒絕已使用的 Token
        # if token_info and token_info.get('is_used'):
        #     return render_template('already_submitted.html', ...)
        
        if not is_valid:
            return render_template('error.html',
                error_title='Token 無效',
                error_message=error_msg,
                server_url=WebConfig.SERVER_URL
            ), 403
        
        # ... 載入題目和答案 ...
        
        return render_template('evaluation_form.html', 
            **form_data,
            resubmission_warning=resubmission_warning,
            last_submission=last_submission
        )
        
    except Exception as e:
        # ... 錯誤處理 ...

# 修改 /api/submit 路由
@app.route('/api/submit', methods=['POST'])
def submit_evaluation():
    """接收評分提交"""
    try:
        data = request.get_json()
        token = data.get('token')
        submissions = data.get('submissions')
        
        # 驗證 Token
        is_valid, token_info, error_msg = db_manager.validate_token(token)
        
        if not is_valid:
            return jsonify({'error': error_msg}), 403
        
        # 【新增】如果是重複提交，先刪除舊資料
        if token_info['is_used'] and WebConfig.ALLOW_RESUBMISSION:
            deleted_count = db_manager.delete_submissions_by_token(token)
            print(f"重複提交，刪除 {deleted_count} 筆舊資料")
        
        # 儲存評分
        evaluator_id = token_info['evaluator_id']
        target_id = token_info['target_id']
        
        submission_ids = []
        for sub in submissions:
            submission_id = db_manager.save_submission({
                'token': token,
                'evaluator_id': evaluator_id,
                'target_id': target_id,
                'question_id': sub['question_id'],
                'score': sub['score'],
                'comment': sub.get('comment', ''),
                'ip_address': request.remote_addr,
                'user_agent': request.headers.get('User-Agent')
            })
            submission_ids.append(submission_id)
        
        # 【修改】更新 Token 提交時間（而非標記為已使用）
        db_manager.update_token_submission(
            token=token,
            ip_address=request.remote_addr,
            user_agent=request.headers.get('User-Agent')
        )
        
        # 記錄日誌
        action_type = 'resubmit' if token_info['is_used'] else 'submit'
        db_manager.log_action(
            token=token,
            action=action_type,
            details=f'提交 {len(submissions)} 個評分',
            ip_address=request.remote_addr,
            user_agent=request.headers.get('User-Agent')
        )
        
        return jsonify({
            'success': True,
            'message': '評分提交成功' + (' (已覆蓋舊資料)' if token_info['is_used'] else ''),
            'submission_ids': submission_ids
        })
        
    except Exception as e:
        # ... 錯誤處理 ...

# 【新增】管理端開關控制路由
@app.route('/admin/toggle-submission', methods=['POST'])
def toggle_submission():
    """切換提交系統開關（需要管理員權限）"""
    # 需要加入管理員認證
    is_open = request.json.get('is_open')
    
    # 更新配置
    # ... 實作細節 ...
    
    return jsonify({'success': True, 'is_open': is_open})
```

#### 4. 前端模板：`evaluation_form.html`

```html
<!-- 在表單開頭加入重複提交警告 -->
{% if resubmission_warning %}
<div class="info-box warning">
    <strong>⚠️ 重複提交提醒：</strong><br>
    • 您已於 {{ last_submission }} 提交過評分<br>
    • 本次提交將<strong>覆蓋</strong>之前的評分資料<br>
    • 請確認後再送出
</div>
{% endif %}

<!-- 修改提交按鈕文字 -->
<button type="submit" class="submit-btn" id="submitBtn">
    {% if resubmission_warning %}
    重新提交（覆蓋舊資料）
    {% else %}
    確認提交
    {% endif %}
</button>
```

#### 5. 結果收集：`stage4_result_collector_web.py`

```python
# 確保只取最新的提交（按時間排序）
def collect_results(self) -> Dict:
    """從資料庫收集評分結果"""
    
    # 【修改】對於每個 token，只取最新的提交
    # 方法 1: SQL 查詢時加入時間排序
    # 方法 2: 後處理時過濾重複
    
    all_submissions = self.db_manager.get_all_submissions()
    
    # 去重處理：每個 (token, question_id) 組合只保留最新的
    unique_submissions = {}
    for sub in all_submissions:
        key = (sub['token'], sub['question_id'])
        if key not in unique_submissions:
            unique_submissions[key] = sub
        else:
            # 比較時間，保留較新的
            existing_time = unique_submissions[key]['submitted_at']
            new_time = sub['submitted_at']
            if new_time > existing_time:
                unique_submissions[key] = sub
    
    # 轉換回列表
    filtered_submissions = list(unique_submissions.values())
    
    # ... 繼續處理 ...
```

---

### 📌 方案 B：完整版（推薦）

新增提交歷史表，完整記錄所有提交。

#### 額外需要的資料庫結構

```sql
-- 新增提交歷史表
CREATE TABLE submission_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    token TEXT NOT NULL,
    evaluator_id TEXT NOT NULL,
    target_id TEXT NOT NULL,
    question_id TEXT NOT NULL,
    score INTEGER NOT NULL,
    comment TEXT,
    submitted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    ip_address TEXT,
    user_agent TEXT,
    version INTEGER DEFAULT 1,  -- 版本號
    is_latest BOOLEAN DEFAULT 1, -- 是否為最新版本
    FOREIGN KEY (token) REFERENCES tokens(token)
);

-- 新增系統配置表
CREATE TABLE system_config (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_by TEXT
);

-- 插入預設配置
INSERT INTO system_config (key, value) VALUES 
    ('submission_open', 'true'),
    ('allow_resubmission', 'true');
```

#### 優點
- ✅ 完整的審計追蹤
- ✅ 可以查看歷史版本
- ✅ 更好的數據分析能力
- ✅ 可以追蹤修改次數

#### 缺點
- ❌ 需要更大的資料庫空間
- ❌ 實作複雜度較高

---

## 🚀 實作步驟建議

### 階段 1：最小可行方案 (MVP)
1. ✅ 修改 `stage0_config_web.py` 加入開關
2. ✅ 修改 `stage2_db_manager.py` 的驗證邏輯
3. ✅ 修改 `stage3_web_server.py` 的提交處理
4. ✅ 測試基本功能

### 階段 2：完善體驗
1. ✅ 更新前端提示訊息
2. ✅ 加入管理介面控制開關
3. ✅ 修改結果收集邏輯
4. ✅ 更新儀表板顯示

### 階段 3：進階功能（可選）
1. ⭐ 加入提交歷史記錄
2. ⭐ 提供版本比較功能
3. ⭐ 加入提交次數限制
4. ⭐ 提供批次操作工具

---

## ⚠️ 注意事項

### 1. 數據一致性
- 確保重複提交時正確刪除舊資料
- 避免出現同一 token 有多份評分的情況

### 2. 競態條件
- 如果有併發提交，需要適當的鎖機制
- 建議使用資料庫事務

### 3. 效能考量
- 如果允許無限次提交，需考慮資料庫效能
- 建議加入提交次數限制（如最多 10 次）

### 4. 安全性
- 管理員開關需要權限驗證
- 防止惡意重複提交攻擊

### 5. 向後兼容
- 確保現有的腳本仍能正常運作
- 保留舊的資料庫結構

---

## 📊 影響評估

### 受影響的功能
- ✅ Token 驗證邏輯
- ✅ 評分提交流程
- ✅ 結果收集與處理
- ✅ 統計報表顯示
- ✅ 儀表板進度追蹤

### 不受影響的功能
- ✅ Vancouver 演算法計算
- ✅ Email 發送
- ✅ Token 生成
- ✅ 任務分配

---

## 🔍 測試計畫

### 單元測試
1. Token 驗證邏輯（開關開啟/關閉）
2. 重複提交資料覆蓋
3. 提交歷史記錄

### 整合測試
1. 完整提交流程
2. 結果收集正確性
3. Vancouver 計算準確性

### 壓力測試
1. 併發重複提交
2. 大量歷史記錄查詢

---

## 📝 配置範例

### `.env` 檔案

```bash
# 提交控制
ALLOW_RESUBMISSION=True          # 是否允許重複提交
SUBMISSION_OPEN=True             # 提交系統是否開放
MAX_SUBMISSION_COUNT=10          # 最大提交次數（0 = 無限制）
```

### 管理命令

```bash
# 關閉提交系統
python3 tool_db_cli.py --close-submission

# 開啟提交系統
python3 tool_db_cli.py --open-submission

# 查看提交歷史
python3 tool_db_cli.py --submission-history <token>

# 清除特定 token 的提交
python3 tool_db_cli.py --clear-submission <token>
```

---

## 💡 建議

**推薦使用方案 A（簡化版）**，理由：
1. ✅ 實作快速，風險低
2. ✅ 滿足核心需求
3. ✅ 易於維護
4. ✅ 可以之後再升級到方案 B

**如果需要完整審計追蹤，再考慮方案 B**。

---

## 📅 時程估計

- **方案 A（簡化版）**：2-3 小時
- **方案 B（完整版）**：6-8 小時

---

**生成時間**：2025-10-21  
**文件版本**：1.0
