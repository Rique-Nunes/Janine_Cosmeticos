# Tarefas

## 1. Checkout e pagamento (alinhar com a cliente)

Hoje o carrinho funciona por completo e o botão de finalizar mostra "em breve".

Decisões da cliente:

- [ ] Como receber: gateway (Mercado Pago, PagBank, Stripe) ou pedido fechado pelo WhatsApp
- [ ] Formas de pagamento: Pix, cartão, boleto. Parcelamento e quem paga os juros
- [ ] Entrega: Correios, transportadora, entrega local, retirada. Regiões atendidas e frete grátis
- [ ] Por quanto tempo reservar o estoque de um pedido não pago
- [ ] Emissão de nota fiscal

Depois das decisões:

- [ ] Modelos `pedidos` e `pedido_itens`, com cópia de nome, preço e endereço no momento da compra
- [ ] Peso e dimensões nos produtos, se o frete for calculado
- [ ] Baixa de estoque na mesma transação do pedido, usando `app/services/estoque.py`
- [ ] Webhook do gateway com assinatura validada e sem efeito duplicado
- [ ] Dados do cartão só nos campos do gateway: número e código de segurança nunca passam pelo nosso servidor
- [ ] Liberar o domínio do gateway na CSP (`frontend/src/proxy.ts`), e nenhum outro script na página de pagamento
- [ ] Preço, desconto e frete recalculados no servidor na hora de fechar o pedido
- [ ] Pedido só vira "pago" pela confirmação do gateway, com o valor conferido. Nunca pela página de retorno
- [ ] Limite de tentativas de pagamento por conta, IP e carrinho, contra teste de cartões roubados. Ativar o antifraude do gateway
- [ ] Reserva de estoque com prazo e limite por cliente, para ninguém prender produtos sem comprar
- [ ] Pedir CPF e endereço no checkout (os campos já existem na conta)
- [ ] Exclusão de conta: hoje apaga tudo. Com pedidos, guardar o que a lei fiscal exige e incluir os pedidos em "Baixar meus dados"

## 2. Depois do checkout

- [ ] Pedidos no painel: lista, detalhe, mudança de status, código de rastreio
- [ ] "Meus pedidos" na conta do cliente
- [ ] Relatórios: vendas por período, mais vendidos, margem
- [ ] E-mails de pedido recebido, pago e enviado

## 3. A cliente precisa fornecer

- [ ] Logo em boa resolução (hoje o nome é escrito em texto)
- [ ] Produtos reais: fotos, descrições, preços, variações e estoque
- [ ] WhatsApp, redes sociais, endereço e CNPJ. Ela mesma preenche no painel, em **Loja**
- [ ] Políticas de troca, entrega e privacidade (LGPD), também em **Loja**. **Publicar antes de divulgar o site**, porque ele já coleta dados pessoais

## 4. Você precisa fornecer

- [ ] Domínio final
- [ ] Resend: domínio verificado e chave de API
- [ ] Google: cliente OAuth ([passos no README](README.md#login-com-google))

## 5. Na VPS

- [ ] Criar banco e usuário e trocar os serviços ([passos no README](README.md#publicar-na-vps))
- [ ] Criar o administrador e ativar a verificação em duas etapas em **Loja**
- [ ] Aplicar os limites por IP do Traefik (já estão no bloco do README) e conferir se a API enxerga o IP real dos visitantes
- [ ] Agendar backup do banco e das fotos, e testar uma restauração
- [ ] Remover o contêiner `janine-db` e o volume `janine_db_data` depois de validar o site novo

Ainda não testado, por depender do servidor ou de credenciais:

- [ ] Regras do Traefik
- [ ] Login com uma conta Google real
- [ ] Recebimento de e-mail pelo Resend

## 6. Ideias

- [ ] Favoritos, cupons e avaliações de clientes
- [ ] Banner da página inicial editável pelo painel
