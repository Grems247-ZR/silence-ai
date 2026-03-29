"""
WebSocket 实时通信服务器
"""

import asyncio
import json
import websockets
from ai_operator.agent import AIOperator


class RealtimeServer:
    """实时 WebSocket 服务器"""
    
    def __init__(self):
        self.connections = set()
        self.agent = AIOperator()
    
    async def register(self, websocket):
        """注册连接"""
        self.connections.add(websocket)
        print(f"新连接: {websocket.remote_address}")
    
    async def unregister(self, websocket):
        """注销连接"""
        self.connections.remove(websocket)
    
    async def send_message(self, websocket, message):
        """发送消息"""
        await websocket.send(json.dumps(message))
    
    async def broadcast(self, message):
        """广播消息"""
        for ws in self.connections:
            try:
                await ws.send(json.dumps(message))
            except:
                pass
    
    async def handle_connection(self, websocket, path):
        """处理连接"""
        await self.register(websocket)
        
        try:
            async for message in websocket:
                data = json.loads(message)
                print(f"收到: {data}")
                
                # 处理消息
                if data.get('type') == 'command':
                    user_input = data.get('input', '')
                    
                    # 执行任务并流式返回结果
                    async for result in self.agent.execute_task(user_input):
                        await self.send_message(websocket, result)
                
                elif data.get('type') == 'ping':
                    await self.send_message(websocket, {'type': 'pong'})
                
                elif data.get('type') == 'status':
                    status = self.agent.get_status()
                    await self.send_message(websocket, {'type': 'status', 'data': status})
        
        finally:
            await self.unregister(websocket)
    
    async def start(self, host='localhost', port=8765):
        """启动服务器"""
        async with websockets.serve(self.handle_connection, host, port):
            print(f"WebSocket 服务器运行在 ws://{host}:{port}")
            await asyncio.Future()  # 永久运行


# 全局实例
realtime_server = RealtimeServer()


async def start_server():
    await realtime_server.start()


if __name__ == '__main__':
    asyncio.run(start_server())
