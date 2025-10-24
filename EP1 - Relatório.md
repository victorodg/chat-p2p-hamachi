# Relatório do Projeto: Chat P2P

**1 - Proposta**

A proposta do EP é um chat p2p em grupo onde usuários dentro de uma rede local podem conversar e trocar arquivos. Para testes foi utilizado o Hamachi para emular uma rede local através da internet.

**2 - Especificação**

O sistema utiliza uma arquitetura **P2P híbrida**. Ele não depende de um servidor central para rotear mensagens, mas usa *broadcasts* UDP para a descoberta de *peers* (outros usuários) e para a troca de mensagens de status e chat. O TCP é usado apenas para a transferência confiável de arquivos e mensagens.

**Protocolo de Comunicação:**

O protocolo opera em duas portas: 5000 (UDP) e 5001 (TCP).

**A. Descoberta e Mensagens (UDP - Porta 5000):**

O UDP foi escolhido para mensagens leves e rápidas que não exigem garantia absoluta de entrega. O `broadcast` (endereçado a `25.255.255.255` na rede Hamachi) permite que uma única mensagem seja enviada para todos os *peers* da rede simultaneamente.

Todas as mensagens UDP seguem um formato JSON:
`{'type': TIPO_DA_MENSAGEM, 'username': NOME_USUARIO, 'data': DADOS}`

  * **Tipos de Mensagem UDP:**
      * `join`: Anuncia a entrada de um novo usuário na rede.
      * `join_ack`: Resposta enviada por *peers* que já estavam online, para que o novo usuário possa descobri-los.
      * `message`: Contém uma mensagem de chat enviada para o grupo (`data` é o texto da mensagem).
      * `typing`: Anuncia que o usuário começou a digitar.
      * `stop_typing`: Anuncia que o usuário parou de digitar.
      * `file_offer`: Anuncia que um arquivo está disponível para download (`data` é um dicionário `{'filename': ...}`).
      * `leave`: Anuncia que o usuário está se desconectando.

**B. Transferência de Arquivos (TCP - Porta 5001):**

O TCP foi escolhido para a transferência de arquivos, pois garante que todos os pacotes sejam entregues na ordem correta, sem corrupção ou perda de dados.

A transferência é uma conexão P2P direta entre o *receptor* e o *remetente*.

  * **Protocolo de Transferência (iniciado pelo comando `/download`):**
    1.  O **Receptor** inicia uma conexão TCP com o IP do Remetente na porta 5001.
    2.  O **Receptor** envia um "cabeçalho de requisição" contendo:
          * Tamanho do arquivo (definido como `0` para indicar que é um *pedido* de download).
          * Nome do arquivo desejado.
          * O diretório onde o receptor deseja salvar.
    3.  O **Remetente** (na função `handle_file_transfer`) recebe esta conexão:
          * Ele lê o tamanho `0` e entende que é um pedido.
          * Ele procura o arquivo solicitado em seu dicionário `outgoing_files`.
          * Se encontrar, o **Remetente** envia de volta o *tamanho real* do arquivo (em bytes). (Se não encontrar, envia `0` como erro).
    4.  O **Receptor** recebe o tamanho real e envia um `b'OK'` para confirmar.
    5.  O **Remetente**, ao receber o `b'OK'`, começa a ler o arquivo do seu disco e a enviá-lo em *chunks* de 4096 bytes.
    6.  O **Receptor** lê os dados da rede e os escreve em seu disco local no caminho desejado.
    7.  A conexão é fechada ao final da transferência.

**3 - Como ler o código**

O código está contido inteiramente no arquivo `chat-p2p.py` e é implementado em uma única classe, `P2PChat`.

  * **Ponto de Entrada (Main):** A execução começa no final do arquivo, na seção `if __name__ == '__main__':`. Ela simplesmente cria uma instância da classe `P2PChat` e chama o método `run()`.
  * `__init__(self)`: O construtor. Ele é responsável por:
      * Pedir o IP do Hamachi ao usuário (essencial para o bind).
      * Configurar os dicionários de *peers*, arquivos, etc.
      * Criar e "amarrar" (bind) os sockets UDP (para broadcast) e TCP (para escuta) às portas 5000 e 5001.
  * `run(self)`: O "coração" da aplicação. Ele:
      * Inicia as duas threads de escuta (`listen_udp` e `listen_tcp`).
      * Pede o nome de usuário.
      * Entra no loop principal (um `while True`) que fica aguardando o `input()` do usuário.
      * Processa os comandos do usuário (como `/send`, `/download`, `/quit`) ou envia mensagens de chat.
  * `listen_udp(self)` e `listen_tcp(self)`: São as funções "ouvintes". Cada uma roda em sua própria *thread* paralela:
      * `listen_udp` escuta por todas as mensagens de broadcast (join, chat, typing, etc.) e as processa.
      * `listen_tcp` apenas escuta por *novas conexões* de entrada (pedidos de arquivo). Quando uma chega, ela dispara uma *nova thread* (`handle_file_transfer`) para cuidar dessa conexão específica, liberando-se para escutar por mais conexões.
  * `handle_file_transfer(self, conn)`: Lado do **Remetente**. Executada em uma thread, cuida de *um* pedido de download de um *peer*, enviando o arquivo solicitado.
  * `download_file(self, file_id, save_dir)`: Lado do **Receptor**. Inicia a conexão TCP e segue o protocolo para *receber* o arquivo.
  * `print_message(self, msg)`: Uma função de utilidade importante que imprime mensagens recebidas na tela sem apagar o que o usuário está digitando no momento (usando o módulo `readline`).

**4 - Como compilar o código**

  * **Ambiente:** Python 3 (testado com Python 3.6+).
  * **Dependências:**
      * Bibliotecas Nativas (já incluídas no Python): `socket`, `threading`, `json`, `os`, `time`.
      * Biblioteca Externa (Necessária para Windows):
          * **Instalação no Windows:** O módulo `readline` (usado para a UI) não existe no Windows. É preciso instalar seu substituto:
            ```pip install pyreadline3```

**5 - Como executar**

  * **Pré-requisitos:**

    1.  Ter o **Python 3** instalado e adicionado ao PATH do sistema.
    2.  Ter o **LogMeIn Hamachi** instalado, configurado, e todos os usuários devem estar na mesma rede Hamachi. https://vpn.net/
    3.  (Se estiver no Windows) Ter instalado a biblioteca `pyreadline3`.
    4.  (Importante) Verificar o **Firewall** tanto no Windows quanto no Linux. É preciso permitir que o Python (ou o script) acesse as portas 5000/UDP e 5001/TCP, ou criar regras específicas para a rede Hamachi.

  * **Instruções de Execução:**

    1.  Cada usuário deve abrir seu terminal.
    2.  Navegar até o diretório onde o arquivo `chat-p2p.py` foi salvo.
    3.  Executar o script:
        ```python chat-p2p.py```
        (ou `python3 chat-p2p.py` se o pacote ```python-is-python3``` não estiver instalado)
    4.  O script irá pedir o IP do Hamachi (`Enter your Hamachi IP...`). Cada usuário deve inserir o seu *próprio* IP do Hamachi (que começa com `25.x.x.x`).
    5.  Em seguida, digitar um nome de usuário.
    6.  O chat estará operacional.

**6 - Considerações Finais**

- Visto que foi feito o bind na porta TCP, não foi possível testar o chat usando dois terminais no mesmo computador.
- Por padrão, não é possível fazer o download para qualquer diretório. É necessário verificar as permissões. Para fins de teste, baixar os arquivos no mesmo diretório onde o programa se encontra já foi suficiente.

Para a realização deste projeto, foi utilizada a ferramenta de IA Google Gemini como assistente de desenvolvimento. O seu uso incluiu:

- A discussão inicial e _brainstorming_ sobre possíveis ideias de aplicações para desenvolver.
- Pesquisa para identificar as bibliotecas Python mais adequadas para a implementação de _sockets_ (TCP/UDP) e _threading_.
- Consulta sobre o funcionamento e a correta implementação dessas bibliotecas, auxiliando na depuração de bugs e na refatoração do código.
- Auxílio na estruturação e formatação final deste relatório.