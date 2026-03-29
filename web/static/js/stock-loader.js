/**
 * 股票加载进度显示组件
 */

class StockLoader {
    constructor(containerId) {
        this.container = document.getElementById(containerId);
        this.interval = null;
        this.init();
    }
    
    init() {
        this.createUI();
        this.startPolling();
    }
    
    createUI() {
        if (!this.container) return;
        
        this.container.innerHTML = `
            <div class="stock-loader-card" style="background: white; border-radius: 12px; padding: 15px; margin-bottom: 20px;">
                <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 10px;">
                    <span style="font-weight: bold;">📊 全市场股票加载</span>
                    <span id="stockCount" style="color: #667eea; font-weight: bold;">0</span>
                </div>
                <div style="background: #f3f4f6; border-radius: 10px; overflow: hidden; margin-bottom: 10px;">
                    <div id="progressBar" style="width: 0%; height: 8px; background: linear-gradient(90deg, #667eea, #764ba2); transition: width 0.3s;"></div>
                </div>
                <div id="loadMessage" style="font-size: 12px; color: #6b7280; margin-bottom: 10px;">等待加载...</div>
                <div id="sectorStats" style="display: grid; grid-template-columns: repeat(5, 1fr); gap: 8px; font-size: 11px;">
                    <div><span style="color: #ef4444;">📈</span> 上证<br><span id="shCount">0</span></div>
                    <div><span style="color: #10b981;">📊</span> 深证<br><span id="szCount">0</span></div>
                    <div><span style="color: #f97316;">🚀</span> 创业板<br><span id="cyCount">0</span></div>
                    <div><span style="color: #8b5cf6;">💡</span> 科创板<br><span id="kcCount">0</span></div>
                    <div><span style="color: #06b6d4;">🏢</span> 北交所<br><span id="bjCount">0</span></div>
                </div>
                <button id="refreshStocksBtn" style="margin-top: 10px; padding: 6px 12px; background: #667eea; color: white; border: none; border-radius: 6px; cursor: pointer; font-size: 12px;">
                    🔄 重新加载
                </button>
            </div>
        `;
        
        document.getElementById('refreshStocksBtn').onclick = () => this.refresh();
    }
    
    startPolling() {
        this.interval = setInterval(() => this.updateStatus(), 1000);
    }
    
    async updateStatus() {
        try {
            const response = await fetch('/api/stocks/status');
            const data = await response.json();
            
            // 更新进度条
            const progress = data.progress || 0;
            document.getElementById('progressBar').style.width = `${progress}%`;
            document.getElementById('stockCount').innerHTML = `${data.total} 只`;
            document.getElementById('loadMessage').innerHTML = data.message || '加载中...';
            
            // 更新板块统计
            if (data.stats && data.stats.by_sector) {
                document.getElementById('shCount').innerHTML = data.stats.by_sector['上证主板'] || 0;
                document.getElementById('szCount').innerHTML = data.stats.by_sector['深证主板'] || 0;
                document.getElementById('cyCount').innerHTML = data.stats.by_sector['创业板'] || 0;
                document.getElementById('kcCount').innerHTML = data.stats.by_sector['科创板'] || 0;
                document.getElementById('bjCount').innerHTML = data.stats.by_sector['北交所'] || 0;
            }
            
            // 如果加载完成，停止轮询
            if (!data.is_loading && data.total > 0) {
                clearInterval(this.interval);
            }
        } catch (error) {
            console.error('获取状态失败:', error);
        }
    }
    
    async refresh() {
        document.getElementById('loadMessage').innerHTML = '正在重新加载...';
        document.getElementById('progressBar').style.width = '0%';
        
        try {
            await fetch('/api/stocks/all?refresh=true');
            this.startPolling();
        } catch (error) {
            console.error('刷新失败:', error);
        }
    }
}

// 页面加载完成后初始化
document.addEventListener('DOMContentLoaded', () => {
    // 在页面顶部添加进度显示
    const container = document.createElement('div');
    container.id = 'stockLoaderContainer';
    document.querySelector('.container').insertBefore(container, document.querySelector('.container').firstChild);
    
    window.stockLoader = new StockLoader('stockLoaderContainer');
});
