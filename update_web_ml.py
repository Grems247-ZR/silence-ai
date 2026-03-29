import re

# 读取现有的 index.html
with open('web/templates/index.html', 'r', encoding='utf-8') as f:
    content = f.read()

# 添加机器学习策略到策略选择下拉框
ml_options = '''
                        <option value="LSTM">🤖 LSTM 深度学习策略</option>
                        <option value="RF">🤖 随机森林策略</option>
                        <option value="RL">🤖 强化学习策略</option>
                        <option value="ENSEMBLE">🤖 集成学习策略</option>'''

# 在策略选择下拉框中添加
content = content.replace(
    '<option value="BOLL">布林带策略</option>',
    '<option value="BOLL">布林带策略</option>' + ml_options
)

# 同样更新回测策略选项
content = content.replace(
    '<option value="BOLL">布林带策略</option>',
    '<option value="BOLL">布林带策略</option>' + ml_options.replace('value="', 'value="').replace('🤖', '🤖')
)

# 保存
with open('web/templates/index.html', 'w', encoding='utf-8') as f:
    f.write(content)

print("✓ 已添加机器学习策略到 Web 界面")
