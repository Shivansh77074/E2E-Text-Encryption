"""
End-to-End Encrypted Messaging Server
This server CANNOT decrypt any messages - it only routes encrypted data
"""

import socket
import threading
import json
import pickle
from datetime import datetime

class E2EServer:
    def __init__(self, host='127.0.0.1', port=5555):
        self.host = host
        self.port = port
        self.clients = {}  # {username: (conn, public_key)}
        self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        
    def start(self):
        self.server_socket.bind((self.host, self.port))
        self.server_socket.listen(5)
        print(f"[SERVER STARTED] Listening on {self.host}:{self.port}")
        print("[ZERO KNOWLEDGE] Server cannot decrypt any messages")
        print("-" * 60)
        
        while True:
            conn, addr = self.server_socket.accept()
            thread = threading.Thread(target=self.handle_client, args=(conn, addr))
            thread.daemon = True
            thread.start()
            
    def handle_client(self, conn, addr):
        """Handle individual client connections"""
        username = None
        try:
            while True:
                data = conn.recv(8192)
                if not data:
                    break
                    
                try:
                    message = pickle.loads(data)
                    msg_type = message.get('type')
                    
                    if msg_type == 'register':
                        username = message['username']
                        public_key = message['public_key']
                        self.clients[username] = (conn, public_key)
                        print(f"[REGISTERED] {username} from {addr}")
                        
                        # Send list of online users
                        users = list(self.clients.keys())
                        response = {'type': 'user_list', 'users': users}
                        conn.send(pickle.dumps(response))
                        
                        # Broadcast new user to all clients
                        self.broadcast_user_list()
                        
                    elif msg_type == 'get_public_key':
                        target = message['target']
                        if target in self.clients:
                            _, pub_key = self.clients[target]
                            response = {
                                'type': 'public_key',
                                'username': target,
                                'public_key': pub_key
                            }
                        else:
                            response = {'type': 'error', 'message': 'User not found'}
                        conn.send(pickle.dumps(response))
                        
                    elif msg_type == 'encrypted_message':
                        # Server just forwards encrypted data - CANNOT READ IT
                        recipient = message['to']
                        if recipient in self.clients:
                            recipient_conn, _ = self.clients[recipient]
                            forward_msg = {
                                'type': 'encrypted_message',
                                'from': message['from'],
                                'encrypted_key': message['encrypted_key'],
                                'encrypted_message': message['encrypted_message'],
                                'timestamp': message['timestamp']
                            }
                            recipient_conn.send(pickle.dumps(forward_msg))
                            print(f"[FORWARDED] Encrypted message from {message['from']} to {recipient}")
                        else:
                            error_response = {'type': 'error', 'message': 'Recipient not online'}
                            conn.send(pickle.dumps(error_response))
                            
                except Exception as e:
                    print(f"[ERROR] Processing message: {e}")
                    
        except Exception as e:
            print(f"[ERROR] Client handler: {e}")
        finally:
            if username and username in self.clients:
                del self.clients[username]
                print(f"[DISCONNECTED] {username}")
                self.broadcast_user_list()
            conn.close()
            
    def broadcast_user_list(self):
        """Send updated user list to all connected clients"""
        users = list(self.clients.keys())
        message = {'type': 'user_list', 'users': users}
        data = pickle.dumps(message)
        
        for username, (conn, _) in list(self.clients.items()):
            try:
                conn.send(data)
            except:
                pass

if __name__ == "__main__":
    server = E2EServer()
    try:
        server.start()
    except KeyboardInterrupt:
        print("\n[SERVER STOPPED]")