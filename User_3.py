"""
End-to-End Encrypted Messaging Client - User B
Generates RSA keys, exchanges public keys, encrypts/decrypts messages
"""

import socket
import threading
import pickle
import tkinter as tk
from tkinter import scrolledtext, messagebox
from Crypto.PublicKey import RSA
from Crypto.Cipher import AES, PKCS1_OAEP
from Crypto.Random import get_random_bytes
from datetime import datetime
import base64

class E2EClient:
    def __init__(self, username, server_host='127.0.0.1', server_port=5555):
        self.username = username
        self.server_host = server_host
        self.server_port = server_port
        
        # Generate RSA key pair (2048-bit)
        print(f"[{username}] Generating RSA key pair...")
        self.private_key = RSA.generate(2048)
        self.public_key = self.private_key.publickey()
        print(f"[{username}] RSA keys generated successfully")
        
        self.public_keys = {}  # {username: RSA_public_key}
        self.socket = None
        self.connected = False
        self.online_users = []
        
        # GUI setup
        self.setup_gui()
        
    def setup_gui(self):
        """Create the Tkinter GUI"""
        self.root = tk.Tk()
        self.root.title(f"E2E Messenger - {self.username}")
        self.root.geometry("600x500")
        
        # Connection frame
        conn_frame = tk.Frame(self.root)
        conn_frame.pack(pady=10)
        
        tk.Label(conn_frame, text="Status:").pack(side=tk.LEFT)
        self.status_label = tk.Label(conn_frame, text="Disconnected", fg="red")
        self.status_label.pack(side=tk.LEFT, padx=5)
        
        self.connect_btn = tk.Button(conn_frame, text="Connect", command=self.connect_to_server)
        self.connect_btn.pack(side=tk.LEFT, padx=5)
        
        # Users frame
        users_frame = tk.Frame(self.root)
        users_frame.pack(pady=5)
        
        tk.Label(users_frame, text="Send to:").pack(side=tk.LEFT)
        self.recipient_var = tk.StringVar()
        self.recipient_menu = tk.OptionMenu(users_frame, self.recipient_var, "")
        self.recipient_menu.pack(side=tk.LEFT, padx=5)
        
        # Chat display
        tk.Label(self.root, text="Messages:").pack()
        self.chat_display = scrolledtext.ScrolledText(self.root, height=20, width=70, state='disabled')
        self.chat_display.pack(pady=5)
        
        # Message input
        input_frame = tk.Frame(self.root)
        input_frame.pack(pady=5)
        
        self.message_entry = tk.Entry(input_frame, width=50)
        self.message_entry.pack(side=tk.LEFT, padx=5)
        self.message_entry.bind('<Return>', lambda e: self.send_message())
        
        self.send_btn = tk.Button(input_frame, text="Send (Encrypted)", command=self.send_message)
        self.send_btn.pack(side=tk.LEFT)
        
        # Key info
        key_frame = tk.Frame(self.root)
        key_frame.pack(pady=5)
        tk.Label(key_frame, text="🔐 Your messages are end-to-end encrypted", fg="green").pack()
        
    def connect_to_server(self):
        """Connect to server and register"""
        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.connect((self.server_host, self.server_port))
            
            # Register with server - send public key
            register_msg = {
                'type': 'register',
                'username': self.username,
                'public_key': self.public_key.export_key()
            }
            self.socket.send(pickle.dumps(register_msg))
            
            self.connected = True
            self.status_label.config(text="Connected", fg="green")
            self.connect_btn.config(state='disabled')
            
            # Start listening thread
            listen_thread = threading.Thread(target=self.receive_messages, daemon=True)
            listen_thread.start()
            
            self.display_message("SYSTEM", "Connected to server. End-to-end encryption active.")
            
        except Exception as e:
            messagebox.showerror("Connection Error", f"Could not connect: {e}")
            
    def receive_messages(self):
        """Listen for incoming messages"""
        while self.connected:
            try:
                data = self.socket.recv(8192)
                if not data:
                    break
                    
                message = pickle.loads(data)
                msg_type = message.get('type')
                
                if msg_type == 'user_list':
                    self.online_users = [u for u in message['users'] if u != self.username]
                    self.update_user_list()
                    
                elif msg_type == 'public_key':
                    username = message['username']
                    pub_key_data = message['public_key']
                    self.public_keys[username] = RSA.import_key(pub_key_data)
                    
                elif msg_type == 'encrypted_message':
                    self.receive_encrypted_message(message)
                    
            except Exception as e:
                if self.connected:
                    print(f"Error receiving: {e}")
                break
                
    def update_user_list(self):
        """Update the recipient dropdown"""
        menu = self.recipient_menu['menu']
        menu.delete(0, 'end')
        
        for user in self.online_users:
            menu.add_command(label=user, command=lambda u=user: self.recipient_var.set(u))
            
        if self.online_users and not self.recipient_var.get():
            self.recipient_var.set(self.online_users[0])
            
    def send_message(self):
        """Encrypt and send message"""
        recipient = self.recipient_var.get()
        message_text = self.message_entry.get().strip()
        
        if not message_text:
            return
            
        if not recipient:
            messagebox.showwarning("No Recipient", "Please select a recipient")
            return
            
        try:
            # Get recipient's public key if we don't have it
            if recipient not in self.public_keys:
                request = {'type': 'get_public_key', 'target': recipient}
                self.socket.send(pickle.dumps(request))
                # Wait briefly for response
                import time
                time.sleep(0.1)
                
            if recipient not in self.public_keys:
                messagebox.showerror("Error", "Could not get recipient's public key")
                return
                
            # ENCRYPTION PROCESS
            # 1. Generate random AES-256 key
            aes_key = get_random_bytes(32)  # 256 bits
            
            # 2. Encrypt message with AES
            cipher_aes = AES.new(aes_key, AES.MODE_EAX)
            ciphertext, tag = cipher_aes.encrypt_and_digest(message_text.encode('utf-8'))
            
            # 3. Encrypt AES key with recipient's RSA public key
            recipient_pub_key = self.public_keys[recipient]
            cipher_rsa = PKCS1_OAEP.new(recipient_pub_key)
            encrypted_aes_key = cipher_rsa.encrypt(aes_key)
            
            # 4. Package encrypted data
            encrypted_data = {
                'nonce': cipher_aes.nonce,
                'tag': tag,
                'ciphertext': ciphertext
            }
            
            # 5. Send to server
            message_packet = {
                'type': 'encrypted_message',
                'from': self.username,
                'to': recipient,
                'encrypted_key': encrypted_aes_key,
                'encrypted_message': encrypted_data,
                'timestamp': datetime.now().strftime("%H:%M:%S")
            }
            
            self.socket.send(pickle.dumps(message_packet))
            
            # Display sent message
            self.display_message(f"You → {recipient}", message_text, sent=True)
            self.message_entry.delete(0, tk.END)
            
        except Exception as e:
            messagebox.showerror("Send Error", f"Could not send message: {e}")
            
    def receive_encrypted_message(self, packet):
        """Decrypt and display received message"""
        try:
            sender = packet['from']
            encrypted_aes_key = packet['encrypted_key']
            encrypted_message = packet['encrypted_message']
            timestamp = packet['timestamp']
            
            # DECRYPTION PROCESS
            # 1. Decrypt AES key using our private RSA key
            cipher_rsa = PKCS1_OAEP.new(self.private_key)
            aes_key = cipher_rsa.decrypt(encrypted_aes_key)
            
            # 2. Decrypt message using decrypted AES key
            cipher_aes = AES.new(aes_key, AES.MODE_EAX, nonce=encrypted_message['nonce'])
            plaintext = cipher_aes.decrypt_and_verify(
                encrypted_message['ciphertext'],
                encrypted_message['tag']
            )
            
            message_text = plaintext.decode('utf-8')
            
            # Display received message
            self.display_message(f"{sender} → You", message_text, sent=False)
            
        except Exception as e:
            self.display_message("SYSTEM", f"Failed to decrypt message: {e}")
            
    def display_message(self, sender, text, sent=None):
        """Display message in chat window"""
        self.chat_display.config(state='normal')
        
        timestamp = datetime.now().strftime("%H:%M:%S")
        
        if sent is True:
            prefix = "📤 "
            color = "blue"
        elif sent is False:
            prefix = "📥 "
            color = "green"
        else:
            prefix = "ℹ️  "
            color = "gray"
            
        self.chat_display.insert(tk.END, f"{prefix}[{timestamp}] {sender}:\n", color)
        self.chat_display.insert(tk.END, f"  {text}\n\n")
        
        self.chat_display.tag_config("blue", foreground="blue")
        self.chat_display.tag_config("green", foreground="green")
        self.chat_display.tag_config("gray", foreground="gray")
        
        self.chat_display.see(tk.END)
        self.chat_display.config(state='disabled')
        
    def run(self):
        """Start the GUI"""
        self.root.mainloop()

if __name__ == "__main__":
    client = E2EClient("Test_User3")
    client.run()

    