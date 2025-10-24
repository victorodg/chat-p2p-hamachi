import socket
import threading
import json
import os
import time
# --- 1. MODIFICAÇÃO PARA WINDOWS ---
try:
    import readline
    HAS_READLINE = True
except ImportError:
    HAS_READLINE = False # Será False no Windows
# --- FIM DA MODIFICAÇÃO ---

class P2PChat:
    def __init__(self):
        self.username = ""
        self.peers = {}  # {ip: nome_de_usuario}
        self.files = {}  # {file_id: (usuario, nome_arquivo, ip)}
        self.file_counter = 0
        self.typing_users = set()
        self.last_typing = 0
        
        self.outgoing_files = {} # {nome_arquivo: caminho_completo}
        
        self.prompt = "> "
        
        self.my_ip = input("Enter your Hamachi IP (e.g., 25.x.x.x): ")
        
        self.udp_port = 5000
        self.tcp_port = 5001
        self.broadcast_addr = ('25.255.255.255', self.udp_port)
        
        self.udp_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.udp_sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        self.udp_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.udp_sock.bind(('0.0.0.0', self.udp_port))
        
        self.tcp_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.tcp_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.tcp_sock.bind(('0.0.0.0', self.tcp_port))
        self.tcp_sock.listen(5)
        
        self.running = True

    # --- 2. MODIFICAÇÃO PARA WINDOWS ---
    def print_message(self, msg):
        if HAS_READLINE:
            try:
                # 1. Obtém o que o usuário está digitando
                current_line = readline.get_line_buffer()
                
                # 2. Limpa a linha atual
                # \r = Retorno de Carro (vai para o início da linha)
                # \033[K = código ANSI para Limpar Linha
                print(f"\r\033[K", end="", flush=True)
                
                # 3. Imprime a nova mensagem, seguida por uma nova linha
                print(f"{msg}\n", end="", flush=True)
                
                # 4. Imprime novamente o prompt e o texto salvo do usuário
                print(self.prompt + current_line, end="", flush=True)
                
            except Exception:
                # Fallback (plano B) para o caso de algo dar errado
                print(f"\r\033[K{msg}\n{self.prompt}", end="", flush=True)
        else:
            # Fallback para Windows (sem readline)
            # Isto ainda terá o bug de "digitando", mas não vai travar
            # \033[K (limpar linha) funciona em terminais modernos do Windows
            print(f"\r\033[K{msg}\n{self.prompt}", end="", flush=True)
    # --- FIM DA MODIFICAÇÃO ---

    def broadcast(self, msg_type, data=None):
        msg = {'type': msg_type, 'username': self.username, 'data': data}
        self.udp_sock.sendto(json.dumps(msg).encode(), self.broadcast_addr)

    def listen_udp(self):
        while self.running:
            try:
                data, addr = self.udp_sock.recvfrom(4096)
                msg = json.loads(data.decode())
                ip = addr[0]
                
                if ip == self.my_ip:
                    continue
                
                if msg['type'] == 'join':
                    self.peers[ip] = msg['username']
                    self.print_message(f"{msg['username']} está online")
                    self.broadcast('join_ack')
                
                elif msg['type'] == 'join_ack':
                    if ip not in self.peers:
                        self.peers[ip] = msg['username']
                        self.print_message(f"{msg['username']} está online")
                
                elif msg['type'] == 'message':
                    self.print_message(f"{msg['username']}: {msg['data']}")
                
                elif msg['type'] == 'typing':
                    user = msg['username']
                    if user not in self.typing_users:
                        self.typing_users.add(user)
                        self.print_message(f"{user} está digitando...")
                
                elif msg['type'] == 'stop_typing':
                    self.typing_users.discard(msg['username'])
                
                elif msg['type'] == 'file_offer':
                    self.file_counter += 1
                    fid = self.file_counter
                    fname = msg['data']['filename']
                    self.files[fid] = (msg['username'], fname, ip)
                    self.print_message(f"{msg['username']} enviou um arquivo: '{fname}' id:{fid}")
                
                elif msg['type'] == 'leave':
                    user = self.peers.pop(ip, msg['username'])
                    self.print_message(f"{user} se desconectou")
            except:
                pass

    def listen_tcp(self):
        while self.running:
            try:
                conn, addr = self.tcp_sock.accept()
                threading.Thread(target=self.handle_file_transfer, args=(conn,), daemon=True).start()
            except:
                pass

    def handle_file_transfer(self, conn):
        try:
            # 1. Recebe tamanho
            size = int(conn.recv(16).decode().strip())
            conn.sendall(b'OK')
            
            # 2. Recebe nome
            fname_len = int(conn.recv(8).decode().strip())
            fname = conn.recv(fname_len).decode()
            conn.sendall(b'OK')

            # 3. Recebe diretório de destino (inútil para o remetente, mas precisamos ler)
            dir_len = int(conn.recv(8).decode().strip())
            conn.recv(dir_len) # Apenas lê e descarta

            if size == 0: # É um pedido de download (size=0)
                # Procura o caminho local do arquivo
                fpath = self.outgoing_files.get(fname)
                
                if not fpath or not os.path.exists(fpath):
                    # Envia tamanho 0 para indicar erro
                    conn.sendall(f"{0:<16}".encode())
                    return

                # Envia o tamanho real do arquivo
                fsize = os.path.getsize(fpath)
                conn.sendall(f"{fsize:<16}".encode())
                conn.recv(2) # Espera 'OK'

                # Envia o arquivo
                with open(fpath, 'rb') as f:
                    while True:
                        chunk = f.read(4096)
                        if not chunk:
                            break
                        conn.sendall(chunk)
            
            else:
                # Lógica antiga de *receber* um arquivo (atualmente não usada)
                self.print_message(f"Recebendo arquivo '{fname}' (lógica não implementada)")

        except Exception as e:
            self.print_message(f"Erro na transferência de arquivo: {e}")
        finally:
            conn.close()

    def send_file(self, fpath, peer_ip):
        # Esta função não está sendo usada pelo /download, mas a deixamos
        try:
            fname = os.path.basename(fpath)
            fsize = os.path.getsize(fpath)
            
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.connect((peer_ip, self.tcp_port))
            
            # Envia tamanho
            sock.sendall(f"{fsize:<16}".encode())
            sock.recv(2)
            
            # Envia nome
            sock.sendall(f"{len(fname):<8}".encode())
            sock.sendall(fname.encode())
            sock.recv(2)
            
            # Envia arquivo
            with open(fpath, 'rb') as f:
                while True:
                    chunk = f.read(4096)
                    if not chunk:
                        break
                    sock.sendall(chunk)
            
            sock.close()
        except Exception as e:
            print(f"Erro ao enviar arquivo: {e}")

    def download_file(self, file_id, save_dir):
        if file_id not in self.files:
            print("ID de arquivo inválido")
            return
        
        username, fname, ip = self.files[file_id]
        sock = None
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.connect((ip, self.tcp_port))
            
            # Envia tamanho (0 indica requisição de download)
            sock.sendall(f"{0:<16}".encode())
            sock.recv(2)
            
            # Envia nome do arquivo
            sock.sendall(f"{len(fname):<8}".encode())
            sock.sendall(fname.encode())
            sock.recv(2)
            
            # Envia diretório de destino
            sock.sendall(f"{len(save_dir):<8}".encode())
            sock.sendall(save_dir.encode())
            
            print(f"Solicitando download de '{fname}'...")

            # --- NOVA LÓGICA DE RECEBIMENTO ---
            # 1. Recebe o tamanho real do arquivo
            fsize_str = sock.recv(16).decode().strip()
            fsize = int(fsize_str)
            
            if fsize == 0:
                print(f"Erro: {username} não pôde enviar o arquivo (não encontrado ou erro).")
                return

            sock.sendall(b'OK') # Confirma que estamos prontos
            
            # 2. Garante que o diretório de destino exista
            os.makedirs(save_dir, exist_ok=True)
            filepath = os.path.join(save_dir, fname)
            
            # 3. Recebe o arquivo
            with open(filepath, 'wb') as f:
                received = 0
                while received < fsize:
                    chunk = sock.recv(min(4096, fsize - received))
                    if not chunk:
                        break
                    f.write(chunk)
                    received += len(chunk)
            
            self.print_message(f"Arquivo '{fname}' baixado com sucesso em '{save_dir}'!")
            # --- FIM DA NOVA LÓGICA ---

        except Exception as e:
            print(f"Erro no download: {e}")
        finally:
            if sock:
                sock.close()

    def run(self):
        # Inicia threads de escuta
        threading.Thread(target=self.listen_udp, daemon=True).start()
        threading.Thread(target=self.listen_tcp, daemon=True).start()
        
        # Anuncia entrada
        time.sleep(0.5)
        
        self.username = input("Digite seu nome de usuário: ").strip()
        self.broadcast('join')
        
        print(f"\nBem-vindo ao chat, {self.username}!")
        print("Digite suas mensagens ou use comandos:")
        print("  /send 'caminho/arquivo' - Enviar arquivo")
        print("  /download id 'diretorio' - Baixar arquivo")
        print("  /quit - Sair\n")
        
        try:
            while self.running:
                msg = input(self.prompt)
                
                if msg == '/quit':
                    break
                
                elif msg.startswith('/send '):
                    fpath = msg[6:].strip().strip("'\"")
                    fpath = os.path.expanduser(fpath) # Expande ~ para /home/user
                    
                    if os.path.exists(fpath):
                        fname = os.path.basename(fpath)
                        # Armazena o caminho completo para o /download funcionar
                        self.outgoing_files[fname] = fpath 
                        self.broadcast('file_offer', {'filename': fname})
                        print(f"Arquivo '{fname}' oferecido ao grupo")
                    else:
                        print(f"Arquivo não encontrado: {fpath}")
                
                elif msg.startswith('/download '):
                    parts = msg.split(maxsplit=2)
                    if len(parts) >= 3:
                        fid = int(parts[1])
                        save_dir = parts[2].strip().strip("'\"")
                        save_dir = os.path.expanduser(save_dir) # Expande ~
                        self.download_file(fid, save_dir)
                
                elif msg:
                    if time.time() - self.last_typing > 2:
                        self.broadcast('typing')
                        self.last_typing = time.time()
                    
                    self.broadcast('stop_typing')
                    self.broadcast('message', msg)
        
        finally:
            self.broadcast('leave')
            self.running = False
            self.udp_sock.close()
            self.tcp_sock.close()

if __name__ == '__main__':
    chat = P2PChat()
    chat.run()