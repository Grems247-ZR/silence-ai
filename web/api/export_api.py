"""
数据导出 API
"""

from flask import Blueprint, request, jsonify, send_file
import sys
from pathlib import Path
import io

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from quant.data_exporter import data_exporter

export_bp = Blueprint('export', __name__)


@export_bp.route('/api/export/trades', methods=['POST'])
def export_trades():
    """导出交易记录"""
    data = request.json
    trades = data.get('trades', [])
    format_type = data.get('format', 'csv')  # csv, excel
    
    if not trades:
        return jsonify({'error': '无交易数据'}), 400
    
    if format_type == 'csv':
        result = data_exporter.export_trades_to_csv(trades)
    elif format_type == 'excel':
        result = data_exporter.export_trades_to_excel(trades)
    else:
        return jsonify({'error': '不支持的格式'}), 400
    
    return jsonify(result)


@export_bp.route('/api/export/performance', methods=['POST'])
def export_performance():
    """导出绩效报告"""
    data = request.json
    performance = data.get('performance', {})
    
    if not performance:
        return jsonify({'error': '无绩效数据'}), 400
    
    result = data_exporter.export_performance_to_json(performance)
    return jsonify(result)


@export_bp.route('/api/export/equity', methods=['POST'])
def export_equity():
    """导出权益曲线"""
    data = request.json
    equity_curve = data.get('equity_curve', [])
    dates = data.get('dates', [])
    
    if not equity_curve:
        return jsonify({'error': '无权益曲线数据'}), 400
    
    result = data_exporter.export_equity_curve_to_csv(equity_curve, dates)
    return jsonify(result)


@export_bp.route('/api/export/strategy', methods=['POST'])
def export_strategy():
    """导出策略代码"""
    data = request.json
    code = data.get('code', '')
    name = data.get('name', 'my_strategy')
    
    if not code:
        return jsonify({'error': '无策略代码'}), 400
    
    result = data_exporter.export_strategy_code(code, name)
    return jsonify(result)


@export_bp.route('/api/export/report', methods=['POST'])
def export_report():
    """导出回测报告"""
    data = request.json
    report = data.get('report', {})
    
    if not report:
        return jsonify({'error': '无报告数据'}), 400
    
    result = data_exporter.export_backtest_report(report)
    return jsonify(result)


@export_bp.route('/api/export/list', methods=['GET'])
def list_exports():
    """列出所有导出文件"""
    exports = data_exporter.list_exports()
    return jsonify({
        'success': True,
        'exports': exports
    })


@export_bp.route('/api/export/download/<filename>', methods=['GET'])
def download_file(filename):
    """下载导出文件"""
    file_data = data_exporter.download_file(filename)
    if file_data:
        return send_file(
            io.BytesIO(file_data),
            as_attachment=True,
            download_name=filename,
            mimetype='application/octet-stream'
        )
    return jsonify({'error': '文件不存在'}), 404


@export_bp.route('/api/export/delete/<filename>', methods=['DELETE'])
def delete_file(filename):
    """删除导出文件"""
    filepath = data_exporter.export_dir / filename
    if filepath.exists():
        filepath.unlink()
        return jsonify({'success': True})
    return jsonify({'error': '文件不存在'}), 404
