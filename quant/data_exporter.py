"""
数据导出模块
支持导出回测报告、交易记录、策略代码等
"""

import pandas as pd
import json
import csv
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional
import io
import base64


class DataExporter:
    """数据导出器"""
    
    def __init__(self, export_dir="data/exports"):
        self.export_dir = Path(export_dir)
        self.export_dir.mkdir(parents=True, exist_ok=True)
    
    def export_trades_to_csv(self, trades: List[Dict], filename: str = None) -> Dict:
        """导出交易记录为 CSV"""
        if not trades:
            return {'success': False, 'error': '无交易数据'}
        
        if filename is None:
            filename = f"trades_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        
        df = pd.DataFrame(trades)
        filepath = self.export_dir / filename
        df.to_csv(filepath, index=False, encoding='utf-8-sig')
        
        return {
            'success': True,
            'filename': filename,
            'filepath': str(filepath),
            'rows': len(df),
            'columns': list(df.columns)
        }
    
    def export_trades_to_excel(self, trades: List[Dict], filename: str = None) -> Dict:
        """导出交易记录为 Excel"""
        if not trades:
            return {'success': False, 'error': '无交易数据'}
        
        if filename is None:
            filename = f"trades_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        
        df = pd.DataFrame(trades)
        filepath = self.export_dir / filename
        
        with pd.ExcelWriter(filepath, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='交易记录', index=False)
            
            # 添加统计信息
            stats = self._calculate_trade_stats(trades)
            stats_df = pd.DataFrame([stats])
            stats_df.to_excel(writer, sheet_name='统计信息', index=False)
        
        return {
            'success': True,
            'filename': filename,
            'filepath': str(filepath),
            'rows': len(df),
            'stats': stats
        }
    
    def export_performance_to_json(self, performance: Dict, filename: str = None) -> Dict:
        """导出绩效报告为 JSON"""
        if filename is None:
            filename = f"performance_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        
        filepath = self.export_dir / filename
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(performance, f, ensure_ascii=False, indent=2)
        
        return {
            'success': True,
            'filename': filename,
            'filepath': str(filepath)
        }
    
    def export_equity_curve_to_csv(self, equity_curve: List[float], dates: List[str], filename: str = None) -> Dict:
        """导出权益曲线为 CSV"""
        if not equity_curve:
            return {'success': False, 'error': '无权益曲线数据'}
        
        if filename is None:
            filename = f"equity_curve_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        
        data = []
        for i, (date, value) in enumerate(zip(dates, equity_curve)):
            data.append({
                'date': date,
                'value': value,
                'return': (value / equity_curve[0] - 1) * 100 if equity_curve[0] > 0 else 0
            })
        
        df = pd.DataFrame(data)
        filepath = self.export_dir / filename
        df.to_csv(filepath, index=False, encoding='utf-8-sig')
        
        return {
            'success': True,
            'filename': filename,
            'filepath': str(filepath),
            'rows': len(df)
        }
    
    def export_strategy_code(self, code: str, name: str, filename: str = None) -> Dict:
        """导出策略代码"""
        if filename is None:
            filename = f"strategy_{name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.py"
        
        filepath = self.export_dir / filename
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(f"# 策略名称: {name}\n")
            f.write(f"# 导出时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write("#" + "=" * 60 + "\n\n")
            f.write(code)
        
        return {
            'success': True,
            'filename': filename,
            'filepath': str(filepath)
        }
    
    def export_backtest_report(self, report: Dict, filename: str = None) -> Dict:
        """导出完整回测报告为 HTML"""
        if filename is None:
            filename = f"backtest_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html"
        
        html = self._generate_report_html(report)
        filepath = self.export_dir / filename
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(html)
        
        return {
            'success': True,
            'filename': filename,
            'filepath': str(filepath)
        }
    
    def _calculate_trade_stats(self, trades: List[Dict]) -> Dict:
        """计算交易统计"""
        if not trades:
            return {}
        
        profits = [t.get('profit', 0) for t in trades if t.get('profit', 0) != 0]
        winning = [p for p in profits if p > 0]
        losing = [p for p in profits if p < 0]
        
        return {
            'total_trades': len(trades),
            'winning_trades': len(winning),
            'losing_trades': len(losing),
            'win_rate': round(len(winning) / len(trades) * 100, 2) if trades else 0,
            'total_profit': round(sum(profits), 2),
            'avg_win': round(sum(winning) / len(winning), 2) if winning else 0,
            'avg_loss': round(abs(sum(losing) / len(losing)), 2) if losing else 0,
            'max_win': round(max(winning), 2) if winning else 0,
            'max_loss': round(min(losing), 2) if losing else 0,
            'profit_factor': round(sum(winning) / abs(sum(losing)), 2) if losing else 0
        }
    
    def _generate_report_html(self, report: Dict) -> str:
        """生成 HTML 报告"""
        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="UTF-8">
            <title>回测报告 - {report.get('symbol', 'Silence AI')}</title>
            <style>
                body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; 
                       background: #0f0f1a; color: #e0e0e0; padding: 20px; }}
                .container {{ max-width: 1200px; margin: 0 auto; }}
                .card {{ background: #1a1a2e; border-radius: 12px; padding: 20px; margin-bottom: 20px; border: 1px solid #2a2a3a; }}
                .title {{ font-size: 24px; font-weight: bold; margin-bottom: 20px; border-left: 4px solid #667eea; padding-left: 12px; }}
                .metric-grid {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 15px; margin-bottom: 20px; }}
                .metric-card {{ background: #0f0f1a; border-radius: 8px; padding: 12px; text-align: center; }}
                .metric-value {{ font-size: 24px; font-weight: bold; color: #667eea; }}
                .metric-label {{ font-size: 12px; color: #888; margin-top: 5px; }}
                table {{ width: 100%; border-collapse: collapse; }}
                th, td {{ padding: 10px; text-align: left; border-bottom: 1px solid #2a2a3a; }}
                th {{ color: #888; font-weight: normal; }}
                .positive {{ color: #10b981; }}
                .negative {{ color: #ef4444; }}
                .footer {{ text-align: center; margin-top: 30px; padding: 20px; color: #888; font-size: 12px; }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="card">
                    <div class="title">📊 回测报告 - {report.get('symbol', 'Silence AI')}</div>
                    <div class="metric-grid">
                        <div class="metric-card"><div class="metric-value">{report.get('total_return', 0)}%</div><div class="metric-label">总收益率</div></div>
                        <div class="metric-card"><div class="metric-value">{report.get('sharpe_ratio', 0)}</div><div class="metric-label">夏普比率</div></div>
                        <div class="metric-card"><div class="metric-value">-{report.get('max_drawdown', 0)}%</div><div class="metric-label">最大回撤</div></div>
                        <div class="metric-card"><div class="metric-value">{report.get('win_rate', 0)}%</div><div class="metric-label">胜率</div></div>
                    </div>
                </div>
                <div class="card">
                    <div style="font-weight: bold; margin-bottom: 15px;">📋 交易记录</div>
                    <div style="overflow-x: auto;">
                        <table>
                            <thead><tr><th>日期</th><th>操作</th><th>价格</th><th>数量</th><th>盈亏</th></tr></thead>
                            <tbody>
                                {"".join([f"<tr><td>{t.get('date', '-')}</td><td class={'positive' if t.get('type')=='BUY' else 'negative'}>{t.get('type', '-')}</td><td>¥{t.get('price', '-')}</td><td>{t.get('quantity', '-')}</td><td class={'positive' if t.get('profit',0)>0 else 'negative'}>¥{t.get('profit', 0)}</td></tr>" for t in report.get('trades', [])[:20]])}
                            </tbody>
                        </table>
                    </div>
                </div>
                <div class="footer">
                    报告生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}<br>
                    Silence AI 量化投资平台
                </div>
            </div>
        </body>
        </html>
        """
        return html
    
    def list_exports(self) -> List[Dict]:
        """列出所有导出文件"""
        exports = []
        for file in self.export_dir.glob("*"):
            exports.append({
                'filename': file.name,
                'size': file.stat().st_size,
                'modified': datetime.fromtimestamp(file.stat().st_mtime).isoformat(),
                'type': file.suffix[1:] if file.suffix else 'unknown'
            })
        return sorted(exports, key=lambda x: x['modified'], reverse=True)
    
    def download_file(self, filename: str) -> Optional[bytes]:
        """下载文件"""
        filepath = self.export_dir / filename
        if filepath.exists():
            with open(filepath, 'rb') as f:
                return f.read()
        return None


data_exporter = DataExporter()
