# MAX67 | Teste do MICOM TEST no Media Nav Standard

Este pacote experimental foi preparado para investigar a reinicialização ao tocar em **MICOM TEST** no MAX57. A tela deve abrir primeiro e os valores devem aparecer aos poucos, começando pela configuração da câmera. O teste em veículo ainda está pendente. A instalação de firmware pode inutilizar o aparelho.

## Antes de instalar

- Use somente em um Media Nav de primeira geração compatível, com MAX57 funcionando normalmente e sem atualização pendente. Confira a [compatibilidade e o procedimento de instalação](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade#before-you-start). Tenha um backup, o código do rádio e uma forma de recuperação.
- Com o veículo estacionado e alimentação estável, coloque apenas `upgrade.lgu` na raiz de um pendrive FAT32. Confira se a versão oferecida é **7.0.6.MAX67**. Mantenha a alimentação e o pendrive conectados até o fim da instalação e das reinicializações. Se aparecer um erro ou uma solicitação inesperada, fotografe a tela e peça orientação antes de continuar.
- Confira a versão instalada no menu do sistema. Retire o pendrive de instalação somente depois da conclusão.

## Primeiro teste, sem alterar configurações

1. Use outro pendrive FAT32 sem `upgrade.lgu`, com o arquivo vazio `mcmtest_activate.ini` na raiz. Se possível, ative **Debugging** no menu do sistema para gravar o diagnóstico.
2. Abra o mesmo menu de testes que já usou no MAX57. Toque uma vez em **MICOM TEST**. Espere dez segundos e observe se os valores aparecem e se a tela permanece aberta.
3. Anote o texto exibido em **RVC**. Se o rádio reiniciar, aparecer **RVC ?** ou o valor não aparecer, pare o teste. Não tente outras opções. Informe em qual etapa isso aconteceu e se o aparelho pediu o código do rádio. Não publique o código.
4. Se a tela estiver estável, saia normalmente e abra novamente para confirmar. Não use **DSI_Config**, **Clear Virgin**, **ClrCnf** nem os botões de redefinição.

## Câmera de ré

Só faça esta etapa se a câmera já estiver instalada, a tela estiver estável e você quiser ativá-la. Se aparecer **RVC Off**, toque uma única vez em **RVC** e aguarde a releitura. Se já aparecer **RVC On**, deixe como está. Se surgir **RVC ?** ou voltar para **Off**, pare e anote o resultado.

Desative **Debugging** antes de retirar o pendrive. Deixe o aparelho desligar completamente pelo procedimento normal do veículo. Ligue novamente e confira se **RVC On** continua aparecendo e se a câmera funciona. A leitura imediata e a configuração após desligar são verificações diferentes.

Registre os resultados na [discussão do MICOM TEST](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/issues/53). Compartilhe os arquivos de diagnóstico somente em particular, pois podem conter dados pessoais.
