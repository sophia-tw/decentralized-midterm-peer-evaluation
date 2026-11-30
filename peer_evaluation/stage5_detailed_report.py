#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
生成詳細的學生評分報告
包含每個學生每題的分數和評語
"""

import json
import pandas as pd
import numpy as np
from datetime import datetime

def generate_detailed_report():
    """生成包含每題分數和評語的詳細報告"""
    # 載入統一配置
    from stage0_config_unified import PeerEvaluationConfig
    config = PeerEvaluationConfig()
    
    print("📊 生成詳細學生評分報告...")
    print("=" * 60)
    
    # 載入學生資料（包含姓名）
    midterm_data_path = config.get_path('stage1_output', 'processed_data')
    with open(midterm_data_path, 'r', encoding='utf-8') as f:
        midterm_data = json.load(f)
    
    # 建立學生ID到姓名的映射
    student_names = {str(sid): info['name'] for sid, info in midterm_data['students'].items()}
    
    # 載入評分結果
    evaluation_results_path = config.get_path('stage5_results', 'evaluation_results_json')
    with open(evaluation_results_path, 'r', encoding='utf-8') as f:
        evaluation_data = json.load(f)
    
    # 載入Vancouver結果
    import os
    vancouver_results_dir = config.ensure_output_dir('stage6_vancouver')
    vancouver_files = [f for f in os.listdir(vancouver_results_dir) 
                      if f.startswith("vancouver_results_") and f.endswith(".json")]
    if not vancouver_files:
        print("❌ 錯誤: 找不到Vancouver結果文件")
        return
    
    latest_file = sorted(vancouver_files)[-1]
    vancouver_results_path = os.path.join(vancouver_results_dir, latest_file)
    print(f"📂 使用Vancouver結果文件: {latest_file}")
    
    with open(vancouver_results_path, 'r', encoding='utf-8') as f:
        vancouver_results = json.load(f)
    
    print(f"📋 處理 {len(evaluation_data['results'])} 位學生的評分數據...")
    
    # 準備詳細報告數據
    detailed_rows = []
    
    for student_id in sorted(evaluation_data['results'].keys()):
        student_name = student_names.get(student_id, '未知')
        student_data = evaluation_data['results'][student_id]
        
        # 獲取Vancouver最終成績
        vancouver_grade = vancouver_results['final_grades'].get(student_id, {})
        final_grade = vancouver_grade.get('final_grade', 'N/A')
        consensus_score = vancouver_grade.get('consensus_score', 'N/A')
        reputation = vancouver_grade.get('reputation', 'N/A')
        protection_used = vancouver_grade.get('protection_used', False)
        
        # 按問題整理評分
        question_data = {}
        for eval_item in student_data['all_evaluations']:
            question_id = eval_item['question_id']
            
            # 只處理 Q1-Q5
            if not question_id.startswith('Q'):
                continue
            
            if question_id not in question_data:
                question_data[question_id] = {
                    'scores': [],
                    'comments': []
                }
            
            question_data[question_id]['scores'].append(eval_item['score'])
            if eval_item.get('comment'):
                question_data[question_id]['comments'].append(eval_item['comment'])
        
        # 為每個問題創建一行
        for q_num in range(1, 6):
            q_id = f'Q{q_num}'
            
            if q_id in question_data:
                scores = question_data[q_id]['scores']
                comments = question_data[q_id]['comments']
                
                avg_score = np.mean(scores) if scores else 0
                score_list = ', '.join(map(str, scores))
                comment_text = ' | '.join(comments) if comments else '(無評語)'
            else:
                avg_score = 0
                score_list = '(無評分)'
                comment_text = '(無評語)'
            
            detailed_rows.append({
                '學生ID': student_id,
                '姓名': student_name,
                '問題': q_id,
                '收到的分數': score_list,
                '平均分數': round(avg_score, 2),
                '評語': comment_text,
                'Vancouver共識分數': consensus_score if q_num == 1 else '',
                'Vancouver最終成績': final_grade if q_num == 1 else '',
                '聲譽分數': reputation if q_num == 1 else '',
                '使用保護機制': '是' if protection_used and q_num == 1 else ('否' if q_num == 1 else '')
            })
    
    # 創建DataFrame
    df = pd.DataFrame(detailed_rows)
    
    # 保存到Excel
    output_dir = config.ensure_output_dir('stage7_reports')
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_path = os.path.join(output_dir, f'detailed_student_report_{timestamp}.xlsx')
    
    # 使用ExcelWriter來設置格式
    with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
        df.to_excel(writer, sheet_name='詳細評分', index=False)
        
        # 獲取工作表
        worksheet = writer.sheets['詳細評分']
        
        # 調整列寬
        worksheet.column_dimensions['A'].width = 10  # 學生ID
        worksheet.column_dimensions['B'].width = 25  # 姓名
        worksheet.column_dimensions['C'].width = 8   # 問題
        worksheet.column_dimensions['D'].width = 15  # 收到的分數
        worksheet.column_dimensions['E'].width = 12  # 平均分數
        worksheet.column_dimensions['F'].width = 60  # 評語
        worksheet.column_dimensions['G'].width = 18  # Vancouver共識分數
        worksheet.column_dimensions['H'].width = 18  # Vancouver最終成績
        worksheet.column_dimensions['I'].width = 12  # 聲譽分數
        worksheet.column_dimensions['J'].width = 15  # 使用保護機制
    
    print(f"\n✅ 詳細報告生成完成！")
    print(f"   - 總學生數: {len(evaluation_data['results'])}")
    print(f"   - 總評分記錄: {len(detailed_rows)}")
    print(f"   - 輸出檔案: {output_path}")
    
    # 顯示範例數據
    print(f"\n📋 報告範例（前15行）:")
    print(df.head(15)[['學生ID', '姓名', '問題', '平均分數', 'Vancouver最終成績']].to_string(index=False))
    
    return output_path

if __name__ == "__main__":
    generate_detailed_report()
