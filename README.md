# chat-p2p-hamachi
A small p2p chat application made for a college project

═══════════════════════════════════════════════════════════════
                    CHAT P2P EM GRUPO
═══════════════════════════════════════════════════════════════

DESCRIÇÃO
---------
Aplicação de chat em grupo peer-to-peer que funciona em redes locais
(WiFi). Permite enviar mensagens, compartilhar arquivos e ver quando
outros usuários estão digitando.


REQUISITOS
----------
- Python 3.6 ou superior
- Todos os usuários devem estar na mesma rede Hamachi
- Portas 5000 (UDP) e 5001 (TCP) devem estar disponíveis
- No windows, instalar o módulo do python pyreadline3


COMO USAR
---------

1. INICIANDO O CHAT
   
   Execute o programa:
   $ python chat-p2p.py
   
   Digite seu nome de usuário quando solicitado.


2. ENVIANDO MENSAGENS
   
   Digite sua mensagem e pressione ENTER:
   > Olá pessoal!
   
   Todos na sala verão:
   <usuário>: Olá pessoal!


3. ENVIANDO ARQUIVOS
   
   Use o comando /send com o caminho do arquivo:
   > /send '/home/usuario/documento.pdf'
   
   Todos verão:
   <usuário> enviou um arquivo: 'documento.pdf' id:1


4. BAIXANDO ARQUIVOS
   
   Use o comando /download com o ID e o diretório de destino:
   > /download 1 '/home/usuario/Meus Downloads'


5. SAINDO DO CHAT
   
   Digite o comando:
   > /quit
   
   Todos verão:
   <usuário> se desconectou


FUNCIONALIDADES
---------------

- Notificação quando alguém entra: "<usuário> está online"
- Mensagens em tempo real: "<usuário>: olá"
- Indicador de digitação: "<usuário> está digitando..."
- Compartilhamento de arquivos via TCP
- Notificação de desconexão: "<usuário> se desconectou"
- Descoberta automática de peers via broadcast UDP


PORTAS UTILIZADAS
-----------------
- Porta 5000/UDP: Mensagens, descoberta e notificações
- Porta 5001/TCP: Transferência de arquivos


FUNCIONAMENTO TÉCNICO
---------------------

1. UDP BROADCAST
   - Descoberta automática de peers na rede
   - Envio de mensagens para todos
   - Notificações de entrada/saída/digitação

2. TCP CONEXÕES
   - Transferência confiável de arquivos
   - Conexão ponto-a-ponto para downloads


SOLUÇÃO DE PROBLEMAS
--------------------

Problema: Não vejo outros usuários
Solução: Verifique se estão na mesma rede WiFi e se o firewall
         não está bloqueando as portas 5000 e 5001

Problema: Erro ao enviar/receber arquivos
Solução: Certifique-se que o caminho existe e você tem permissões
         de leitura/escrita

Problema: "Address already in use"
Solução: Aguarde alguns segundos ou finalize outros processos usando
         as portas 5000/5001


EXEMPLOS DE USO
---------------

Conversa simples:
> Olá!
> Como vocês estão?

Enviar foto:
> /send /home/<usuário>/foto.jpg

Baixar arquivo:
> /download 1 /home/<usuário>/Downloads

Sair:
> /quit

═══════════════════════════════════════════════════════════════
               Para sair do chat digite: /quit
═══════════════════════════════════════════════════════════════
