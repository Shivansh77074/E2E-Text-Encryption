# End-to-End Encrypted Messaging System

## Encryption Working

### 1. Key Generation
- Each client creates a **2048-bit RSA key pair** when it starts.
- The **private key stays on the client**.
- The **public key is uploaded to the server** so other users can request it.

### 2. Sharing Public Keys
- The server stores **only public keys**.
- When a client wants to talk to another client, it asks the server for their public key.
- Since the server never sees any private keys, it **cannot decrypt anything**.

### 3. Sending a Message
If **User 1** wants to message **User 2**:

1. User 1 creates a **random 256-bit AES key**.  
2. User 1 encrypts the message using **AES**.  
3. User 1 encrypts the AES key using **User 2’s public RSA key**.  
4. User 1 sends both encrypted parts to the server.  
5. The server only **forwards** the data and cannot read it.

### 4. Receiving a Message
When **User 2** receives the message:

1. User 2 decrypts the AES key using **their RSA private key**.  
2. User 2 uses that AES key to **decrypt the message**.  
3. The server never sees any plaintext at any point.

---

## What Makes It Secure
- The server never stores or receives **private keys**.  
- Each message uses a **new AES key**, increasing security.  
- Uses strong cryptographic standards: **RSA-2048** and **AES-256**.  
- Anyone intercepting traffic only sees **encrypted bytes**.

---

# Installation

### Step 1: Install Required Library
```sh
pip install pycryptodome
```

### Step 2: Prepare the Project Folder
```
server.py
client_1.py
client_2.py
```

---

# Setting It Up on Windows

### Step 1: Place the Files
Make sure all three files are in one folder.

### Step 2: Run the Server
```sh
cd C:\path\to\folder
python server.py
```

### Step 3: Start Client 1
```sh
python client_1.py
```

### Step 4: Start Client 2
```sh
python client_2.py
```

### Step 5: Check the Server Window
Both users should appear as registered.

---

# Testing the Encrypted Messaging

### Test 1: User 1 → User 2
- Select User 2  
- Send a message  
- User 2 sees decrypted output  

### Test 2: User 2 → User 1
User 2 replies normally.

### Test 3: More Messages
Every message uses a **fresh AES key**.

---

# What You Should Notice

### On the Server
- Only encrypted blobs appear  
- No plaintext messages  

### On the Clients
- RSA keys generated at startup  
- Private keys never leave the machine  
- Messages decrypt only on the correct client  

---

# Folder Structure
```
project/
   server.py
   client_1.py
   client_2.py
```

---

# Common Problems and Fixes

### No module named Crypto
```sh
pip install pycryptodome
```

### Port already in use
Restart the server.

### Client can’t connect
- Server running  
- Firewall not blocking  
- Using 127.0.0.1:5555  

### Messages not showing
- Both clients connected  
- Correct recipient selected  

---

# Extra Security Checks
- Server window shows only encrypted blobs  
- User list updates when someone disconnects  
- Reconnection generates a fresh RSA key pair  
