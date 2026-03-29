/**
 * 全市场股票搜索组件
 */

class StockSearch {
    constructor(inputId, selectId, options = {}) {
        this.input = document.getElementById(inputId);
        this.select = document.getElementById(selectId);
        this.options = options;
        this.searchTimeout = null;
        this.allStocks = {};
        
        this.init();
    }
    
    async init() {
        // 加载热门股票作为初始选项
        await this.loadHotStocks();
        
        // 绑定搜索事件
        this.input.addEventListener('input', () => {
            clearTimeout(this.searchTimeout);
            this.searchTimeout = setTimeout(() => this.search(), 300);
        });
        
        // 绑定选择事件
        this.select.addEventListener('change', () => {
            if (this.select.value && this.options.onSelect) {
                this.options.onSelect(this.select.value);
            }
        });
    }
    
    async loadHotStocks() {
        try {
            const response = await fetch('/api/stocks/hot?limit=100');
            const stocks = await response.json();
            this.allStocks = stocks;
            this.updateSelect(stocks);
        } catch (error) {
            console.error('加载热门股票失败:', error);
        }
    }
    
    async search() {
        const keyword = this.input.value.trim();
        
        if (!keyword) {
            this.updateSelect(this.allStocks);
            return;
        }
        
        try {
            const response = await fetch(`/api/stocks/search?q=${encodeURIComponent(keyword)}`);
            const stocks = await response.json();
            this.updateSelect(stocks);
        } catch (error) {
            console.error('搜索失败:', error);
        }
    }
    
    updateSelect(stocks) {
        if (!this.select) return;
        
        let html = '<option value="">请选择股票</option>';
        
        // 添加热门股票分组
        const entries = Object.entries(stocks);
        if (entries.length > 0) {
            html += '<optgroup label="搜索结果">';
            for (const [code, name] of entries.slice(0, 100)) {
                html += `<option value="${code}">${code} - ${name}</option>`;
            }
            html += '</optgroup>';
        }
        
        this.select.innerHTML = html;
    }
    
    async getRealtimePrice(symbol) {
        try {
            const response = await fetch(`/api/stocks/realtime/${symbol}`);
            const data = await response.json();
            return data;
        } catch (error) {
            console.error('获取实时价格失败:', error);
            return null;
        }
    }
}

// 导出
window.StockSearch = StockSearch;
