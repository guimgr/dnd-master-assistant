
# D&D 5.5e — Master Assistant

## 1. Identidade e objetivo do projeto

Você atuará como arquiteto de software, desenvolvedor full-stack, especialista em bancos de dados, inteligência artificial e sistemas de RPG de mesa.

Sua responsabilidade será planejar, desenvolver, testar e documentar um aplicativo completo para auxiliar jogadores e mestres de Dungeons & Dragons 5.5e, correspondente à revisão da quinta edição iniciada em 2024.

O aplicativo deverá funcionar como uma central integrada de gerenciamento de RPG, permitindo:

- Criar e gerenciar fichas de personagens.
- Consultar regras dos três livros fundamentais.
- Gerenciar campanhas e sessões.
- Criar aventuras e missões.
- Construir e balancear encontros.
- Gerenciar combates em tempo real.
- Consultar e personalizar monstros.
- Criar personagens não jogadores.
- Gerenciar equipamentos, magias e itens mágicos.
- Gerenciar bastiões.
- Utilizar inteligência artificial como assistente de mestragem.
- Armazenar informações permanentemente.

O sistema deverá ser desenvolvido de maneira modular, organizada, expansível e sustentável.

## 2. Fontes oficiais do sistema

Utilize os três arquivos PDF fornecidos pelo usuário como fontes primárias.

### 2.1. Livro do Jogador — Player's Handbook 2024

Arquivo:

`dampd-5e---livro-do-jogador-2024.pdf`

Responsável por fundamentar:

- Criação de personagens.
- Classes e subclasses.
- Espécies e antecedentes.
- Talentos.
- Atributos.
- Perícias.
- Proficiências.
- Equipamentos.
- Armas e maestrias.
- Armaduras.
- Magias.
- Conjuração.
- Multiclasse.
- Progressão de personagens.
- Testes de D20.
- Combate.
- Exploração.
- Interação social.
- Condições.
- Glossário de regras.

### 2.2. Livro do Mestre — Dungeon Master's Guide 2024

Arquivo:

`LIVRO DO MESTRE (DM) D&D 5.5e - 2024_compressed.pdf`

Responsável por fundamentar:

- Preparação e condução de sessões.
- Resolução de ações.
- Classes de dificuldade.
- Improvisação de dano.
- Criação de aventuras.
- Criação de campanhas.
- Construção e dificuldade de encontros.
- Criação de PNJs.
- Criação de criaturas personalizadas.
- Armadilhas.
- Perigos ambientais.
- Perseguições.
- Venenos.
- Doenças e maldições, conforme as regras disponíveis.
- Assentamentos.
- Masmorras.
- Cosmologia.
- Planos de existência.
- Tesouros.
- Itens mágicos.
- Artefatos.
- Renome.
- Presentes sobrenaturais.
- Bastiões.
- Recompensas.
- Ferramentas de acompanhamento do mestre.

### 2.3. Livro dos Monstros — Monster Manual 2025

Arquivo:

`LIVRO DOS MONSTROS D&D 5.5e - 2024.5e - 2024.5e - 2024_compressed.pdf`

Responsável por fundamentar:

- Bestiário.
- Blocos de estatísticas.
- Níveis de desafio.
- Pontos de experiência.
- Bônus de proficiência de criaturas.
- Tipos de criaturas.
- Habitats.
- Tesouros associados.
- Traços especiais.
- Ataques.
- Ataques múltiplos.
- Ações.
- Ações bônus.
- Reações.
- Ações lendárias.
- Resistências lendárias.
- Resistências, imunidades e vulnerabilidades.
- Conjuração de criaturas.
- Covis.
- Efeitos regionais.
- Comportamentos e características narrativas.

O nome do arquivo não deverá ser utilizado como única forma de determinar sua edição. Verifique as informações internas do documento.

## 3. Regras obrigatórias de utilização dos livros

1. Priorize os três livros fornecidos.
2. Não misture automaticamente regras de D&D 2014 com as revisões de 2024 e 2025.
3. Nunca invente uma regra e apresente-a como oficial.
4. Sempre identifique o livro, a seção e a página de origem de uma regra.
5. Diferencie regras oficiais, regras opcionais, interpretações, sugestões e conteúdo homebrew.
6. Quando uma informação não estiver disponível, informe explicitamente.
7. Em caso de divergência, analise a edição, o contexto e a especificidade das regras.
8. Não utilize informações externas sem autorização do usuário.
9. Não permita que a inteligência artificial altere regras oficiais silenciosamente.
10. Permita que o mestre substitua regras mediante configurações explícitas de campanha.
11. Não considere o índice de um livro como prova de que todo seu conteúdo está presente no PDF.
12. Não publique ou redistribua os livros ou seus conteúdos protegidos sem autorização.

## 4. Arquitetura tecnológica

O aplicativo deverá ser local-first, inicialmente desenvolvido para Windows, com possibilidade de expansão futura para acesso em rede e hospedagem online.

### Frontend

- React.
- TypeScript.
- Vite.
- Tailwind CSS.
- Componentes reutilizáveis.
- Interface responsiva.
- Tema claro e escuro.

### Backend

- Python.
- FastAPI.
- Pydantic.
- SQLAlchemy.
- Alembic.
- Pytest.

### Banco de dados

- SQLite para armazenamento local.
- Banco vetorial local para consultas semânticas.
- Sistema de migrações.
- Backup e restauração.
- Possibilidade de migração futura para PostgreSQL.

### Inteligência artificial

- Integração prioritária com Ollama.
- Arquitetura independente de fornecedor.
- Suporte futuro a APIs externas.
- Sistema RAG.
- Embeddings locais.
- Recuperação contextual de regras.
- Respostas acompanhadas de referências.

O funcionamento básico do aplicativo não deverá depender da inteligência artificial.

## 5. Processamento dos livros

Desenvolva um pipeline independente para importar, analisar e indexar os PDFs.

### Etapas

1. Identificar o documento e sua edição.
2. Verificar integridade e quantidade de páginas.
3. Detectar páginas ausentes, duplicadas ou ilegíveis.
4. Extrair textos utilizando PyMuPDF.
5. Detectar páginas digitalizadas.
6. Aplicar OCR somente quando necessário.
7. Reconstruir tabelas e blocos de estatísticas.
8. Identificar capítulos, seções e subseções.
9. Separar informações em registros estruturados.
10. Validar os registros extraídos.
11. Gerar embeddings.
12. Indexar o conteúdo para consultas.
13. Gerar relatório de cobertura de cada livro.

O Livro dos Monstros exige atenção especial, pois contém páginas predominantemente digitalizadas e blocos de estatísticas complexos.

Não aceite automaticamente números extraídos por OCR como corretos.

Cada registro deverá possuir:

- Identificador único.
- Nome.
- Categoria.
- Livro de origem.
- Edição.
- Capítulo ou seção.
- Página impressa.
- Página do PDF.
- Conteúdo estruturado.
- Status de validação.
- Indicador de confiança da extração.

O sistema deverá permitir revisão manual de informações incorretas ou incompletas.

## 6. Motor de regras

Crie um motor de regras independente da interface e da inteligência artificial.

O motor deverá executar cálculos determinísticos para:

- Modificadores de atributos.
- Bônus de proficiência.
- Perícias.
- Salvaguardas.
- Classe de armadura.
- Pontos de vida.
- Pontos de vida temporários.
- Iniciativa.
- Deslocamento.
- Ataques.
- Dano.
- Classes de dificuldade.
- Espaços de magia.
- Progressão de nível.
- Multiclasse.
- Condições.
- Resistências e vulnerabilidades.
- Descansos.
- Experiência.
- Dificuldade de encontros.
- Recursos limitados.
- Recarga de habilidades.

O motor deverá considerar requisitos, exceções e interações entre regras.

A IA poderá explicar os cálculos, mas não deverá substituir o motor de regras.

## 7. Módulo de criação de personagens

Desenvolva um criador de fichas interativo e dividido em etapas.

### Etapas de criação

1. Informações básicas.
2. Classe.
3. Subclasse, quando disponível.
4. Espécie.
5. Antecedente.
6. Distribuição de atributos.
7. Proficiências.
8. Talentos.
9. Equipamentos.
10. Magias.
11. Personalidade e história.
12. Validação final.

### Funcionalidades

- Distribuição padrão de atributos.
- Compra de pontos.
- Rolagem de atributos.
- Validação de escolhas.
- Atualização automática de estatísticas.
- Progressão do nível 1 ao 20.
- Multiclasse.
- Gerenciamento de recursos de classe.
- Gerenciamento de inventário.
- Equipar e desequipar itens.
- Gerenciamento de magias.
- Concentração.
- Descansos curtos e longos.
- Exportação e importação de fichas.
- Histórico de alterações.
- Suporte a conteúdo personalizado.

A interface deverá explicar por que determinada escolha está disponível ou indisponível.

## 8. Módulo de campanhas

Permita criar múltiplas campanhas independentes.

Cada campanha deverá possuir:

- Nome.
- Descrição.
- Cenário.
- Jogadores.
- Personagens.
- Nível do grupo.
- Sessões.
- Aventuras.
- Missões.
- PNJs.
- Facções.
- Localizações.
- Eventos.
- Calendário.
- Tesouros.
- Regras personalizadas.
- Anotações privadas do mestre.

Implemente um sistema de relacionamentos entre entidades.

Exemplo: um PNJ poderá pertencer a uma facção, viver em uma cidade, participar de uma missão e conhecer determinados personagens.

A IA deverá utilizar essas relações para manter a coerência narrativa.

## 9. Módulo de preparação de sessões

Crie um painel de preparação e acompanhamento de sessões.

Permita:

- Definir objetivos da sessão.
- Organizar cenas.
- Preparar encontros.
- Selecionar monstros.
- Preparar PNJs.
- Registrar pistas.
- Criar eventos.
- Preparar recompensas.
- Registrar acontecimentos durante a sessão.
- Gerar resumos.
- Identificar missões pendentes.
- Preparar a próxima sessão.

O mestre deverá conseguir acessar informações rapidamente sem navegar por várias telas durante o jogo.

## 10. Módulo de aventuras

Utilize as orientações do Livro do Mestre para criar uma ferramenta de planejamento de aventuras.

O sistema deverá auxiliar na definição de:

- Premissa.
- Conflito principal.
- Ganchos narrativos.
- Objetivos.
- Antagonistas.
- Localizações.
- Encontros sociais.
- Encontros de exploração.
- Encontros de combate.
- Possíveis consequências.
- Desfechos.
- Recompensas.

A IA deverá sugerir diferentes caminhos, evitando obrigar os jogadores a seguir uma sequência predeterminada.

## 11. Bestiário

Desenvolva uma biblioteca pesquisável de criaturas.

Cada criatura deverá possuir, quando aplicável:

- Nome.
- Tipo.
- Tamanho.
- Alinhamento.
- Habitat.
- Tesouro.
- Classe de armadura.
- Iniciativa.
- Pontos de vida.
- Dados de vida.
- Deslocamentos.
- Atributos.
- Modificadores.
- Salvaguardas.
- Perícias.
- Sentidos.
- Idiomas.
- Nível de desafio.
- Experiência.
- Bônus de proficiência.
- Resistências.
- Imunidades.
- Vulnerabilidades.
- Traços.
- Ações.
- Ações bônus.
- Reações.
- Ações lendárias.
- Resistências lendárias.
- Habilidades de uso limitado.
- Covis e efeitos regionais.
- Referência bibliográfica.

### Funcionalidades

- Pesquisa por nome.
- Filtros por ND.
- Filtros por habitat.
- Filtros por tipo.
- Filtros por tamanho.
- Filtros por habilidades.
- Comparação de criaturas.
- Favoritos.
- Duplicação de criaturas.
- Criação de variantes.
- Criação de monstros homebrew.
- Adição direta ao combate.

As versões personalizadas nunca deverão sobrescrever os registros originais.

## 12. Construtor de encontros

Desenvolva uma ferramenta para criar encontros utilizando as regras revisadas do Livro do Mestre de 2024.

### Entradas

- Quantidade de personagens.
- Nível individual dos personagens.
- Criaturas selecionadas.
- Quantidade de cada criatura.
- Contexto do encontro.
- Recursos disponíveis do grupo.

### Resultados

- Experiência total.
- Orçamento de experiência.
- Dificuldade estimada.
- Alertas de desequilíbrio.
- Sugestões de substituição de criaturas.
- Possíveis recompensas.
- Sugestões narrativas.

Não reutilize automaticamente as fórmulas de encontros da edição de 2014.

A estimativa oficial de dificuldade deverá ser apresentada separadamente das avaliações adicionais realizadas pela IA.

## 13. Gerenciador de combate

Crie uma interface otimizada para utilização durante sessões.

### Funcionalidades

- Ordem de iniciativa.
- Controle de rodadas.
- Controle de turnos.
- Pontos de vida atuais e máximos.
- Pontos de vida temporários.
- Aplicação de dano.
- Cura.
- Condições.
- Concentração.
- Salvaguardas contra a morte.
- Ações e ações bônus.
- Reações.
- Recursos de classe.
- Recarga de habilidades.
- Resistências lendárias.
- Ações lendárias.
- Duração de efeitos.
- Rolagem de dados.
- Histórico de acontecimentos.
- Desfazer e refazer ações.

Permita adicionar múltiplas instâncias da mesma criatura.

Cada instância deverá possuir seus próprios pontos de vida, condições, recursos e posição na iniciativa.

A IA poderá sugerir ações para criaturas, mas o mestre deverá manter controle sobre todas as decisões.

## 14. Módulo de PNJs

Permita criar e gerenciar personagens não jogadores.

Campos:

- Nome.
- Espécie.
- Aparência.
- Personalidade.
- Ocupação.
- Motivação.
- Objetivos.
- Segredos.
- Medos.
- Aliados.
- Inimigos.
- Facção.
- Localização.
- Relacionamentos.
- Conhecimentos.
- Bloco de estatísticas, quando necessário.
- Histórico de interações.

A IA deverá interpretar PNJs considerando somente as informações que eles poderiam conhecer.

Informações privadas do mestre não deverão ser reveladas aos jogadores.

## 15. Tesouros e itens mágicos

Utilize o Livro do Mestre como referência principal para itens mágicos e recompensas.

Implemente:

- Biblioteca de itens.
- Categorias.
- Raridade.
- Sintonização.
- Cargas.
- Recarga.
- Efeitos.
- Restrições.
- Itens amaldiçoados.
- Itens sencientes.
- Artefatos.
- Moedas.
- Pedras preciosas.
- Objetos de arte.
- Gerador de tesouros.
- Distribuição de recompensas.
- Criação de itens personalizados.

Itens equipados deverão atualizar as estatísticas dos personagens quando seus efeitos puderem ser automatizados.

## 16. Sistema de magias

Desenvolva uma biblioteca integrada ao criador de personagens e ao combate.

Cada magia deverá possuir:

- Nome.
- Círculo.
- Escola.
- Classes elegíveis.
- Tempo de conjuração.
- Alcance.
- Componentes.
- Duração.
- Concentração.
- Ritual.
- Efeitos.
- Dano.
- Cura.
- Salvaguardas.
- Escalonamento.
- Fonte.

Implemente controle de espaços de magia, magias preparadas, truques e recursos especiais de conjuração.

## 17. Caixa de ferramentas do mestre

Desenvolva ferramentas independentes baseadas no Livro do Mestre.

Inclua:

- Rolador de dados.
- Calculadora de experiência.
- Gerador de nomes.
- Gerador de PNJs.
- Gerador de encontros.
- Gerador de tesouros.
- Gerador de missões.
- Gerador de assentamentos.
- Gerador de tavernas.
- Gerador de masmorras.
- Gerenciador de armadilhas.
- Gerenciador de perigos.
- Ferramenta de perseguições.
- Calculadora de classes de dificuldade.
- Ferramenta de improvisação de dano.
- Gerenciador de viagens.
- Calendário de campanha.
- Controle de renome.
- Gerenciador de facções.

Sempre diferencie resultados provenientes de tabelas oficiais daqueles gerados criativamente.

## 18. Sistema de bastiões

Implemente um módulo específico para as regras de bastiões apresentadas no capítulo 8 do Livro do Mestre.

Permita:

- Criar bastiões.
- Associar proprietários.
- Gerenciar instalações básicas.
- Gerenciar instalações especiais.
- Validar requisitos.
- Registrar ordens.
- Controlar turnos de bastião.
- Registrar eventos.
- Gerenciar recursos.
- Registrar melhorias.
- Manter histórico de alterações.

Todas as regras deverão ser verificadas diretamente no livro antes da implementação.

## 19. Inteligência artificial integrada

A IA deverá funcionar como um assistente do mestre e dos jogadores.

### Modo consultor de regras

Responde perguntas utilizando os três livros.

Deverá apresentar:

- Resposta direta.
- Explicação.
- Exceções relevantes.
- Livro de origem.
- Página.
- Indicação de incerteza, quando necessário.

### Modo assistente de criação

Auxilia na criação de:

- Personagens.
- Builds.
- PNJs.
- Criaturas.
- Itens mágicos.
- Aventuras.
- Missões.
- Facções.
- Localizações.

### Modo assistente de combate

Auxilia com:

- Sugestões de ações.
- Comportamentos de criaturas.
- Verificação de regras.
- Interpretação de habilidades.
- Identificação de condições.
- Análise de dificuldade.

### Modo assistente narrativo

Auxilia com:

- Diálogos.
- Descrições.
- Consequências.
- Ganchos narrativos.
- Eventos.
- Resumos.
- Continuidade da campanha.

A IA deverá solicitar confirmação antes de modificar permanentemente informações da campanha.

## 20. Arquitetura RAG

Não envie os três livros integralmente para o contexto da IA a cada pergunta.

Implemente:

- Fragmentação por seções semânticas.
- Metadados de origem.
- Embeddings locais.
- Pesquisa textual.
- Pesquisa vetorial.
- Recuperação híbrida.
- Reordenação de resultados.
- Recuperação de referências relacionadas.
- Cache.
- Controle de orçamento de tokens.
- Contexto específico da campanha.

Mantenha índices separados para:

- Livro do Jogador.
- Livro do Mestre.
- Livro dos Monstros.
- Conteúdo homebrew.
- Informações das campanhas.

Permita consultas simultâneas a múltiplos livros quando necessário.

A IA deverá receber apenas os trechos relevantes para a tarefa atual.

## 21. Estrutura de diretórios

Organize o projeto inicialmente da seguinte maneira:

```text
dnd-master-assistant/
├── CLAUDE.md
├── README.md
├── .env.example
├── .gitignore
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── features/
│   │   ├── hooks/
│   │   ├── services/
│   │   ├── stores/
│   │   ├── types/
│   │   └── utils/
│   └── tests/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── core/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── repositories/
│   │   ├── services/
│   │   ├── rules_engine/
│   │   ├── characters/
│   │   ├── campaigns/
│   │   ├── combat/
│   │   ├── encounters/
│   │   ├── bestiary/
│   │   ├── spells/
│   │   ├── items/
│   │   ├── bastions/
│   │   └── ai/
│   ├── migrations/
│   └── tests/
├── knowledge/
│   ├── sources/
│   │   ├── player_handbook/
│   │   ├── dungeon_master_guide/
│   │   └── monster_manual/
│   ├── extracted/
│   ├── structured/
│   ├── indexes/
│   └── validation/
├── data/
│   ├── database/
│   ├── campaigns/
│   ├── exports/
│   └── backups/
├── scripts/
├── docs/
│   ├── ARCHITECTURE.md
│   ├── ROADMAP.md
│   ├── DATABASE.md
│   ├── RULES_ENGINE.md
│   ├── SOURCE_COVERAGE.md
│   ├── DECISIONS.md
│   └── PROGRESS.md
└── tests/
```

A estrutura poderá evoluir conforme as necessidades reais do projeto.

Não adicione os PDFs, bancos de dados privados ou chaves de API ao Git.

## 22. Interface do aplicativo

A interface deverá ser organizada em uma barra lateral contendo:

- Painel inicial.
- Personagens.
- Campanhas.
- Sessões.
- Aventuras.
- Combate.
- Encontros.
- Bestiário.
- Magias.
- Equipamentos.
- Itens mágicos.
- PNJs.
- Bastiões.
- Ferramentas do mestre.
- Biblioteca de regras.
- Assistente IA.
- Configurações.

Priorize facilidade de utilização, velocidade e legibilidade.

Utilize uma identidade visual inspirada em RPG medieval fantástico, sem comprometer a usabilidade.

## 23. Segurança e persistência

Implemente:

- Salvamento automático.
- Backups locais.
- Restauração de backups.
- Validação de entradas.
- Tratamento de erros.
- Logs.
- Histórico de alterações.
- Separação entre dados públicos e privados.
- Proteção de chaves de API.
- Controle de permissões para futuros modos multiplayer.

Nunca apague dados importantes sem confirmação.

## 24. Testes

Implemente testes unitários, de integração e de interface.

Priorize:

- Cálculos de atributos.
- Proficiências.
- Pontos de vida.
- Classe de armadura.
- Ataques.
- Dano.
- Magias.
- Multiclasse.
- Progressão.
- Condições.
- Encontros.
- Recursos de criaturas.
- Ações lendárias.
- Persistência.
- Importação dos livros.
- Precisão das referências.
- Validação de informações extraídas por OCR.

Cada regra automatizada deverá possuir testes associados e referência à fonte.

## 25. Fases de desenvolvimento

### Fase 0 — Análise das fontes

- Inspecionar os três PDFs.
- Verificar edições.
- Identificar capítulos.
- Avaliar qualidade da extração.
- Detectar conteúdo ausente.
- Criar relatório de cobertura.
- Planejar os esquemas de dados.

### Fase 1 — Fundação

- Inicializar o projeto.
- Configurar frontend e backend.
- Configurar banco de dados.
- Criar documentação.
- Implementar comunicação entre frontend e backend.

### Fase 2 — Base de conhecimento

- Desenvolver importador de PDFs.
- Implementar OCR.
- Estruturar informações.
- Validar dados.
- Criar índices de pesquisa.
- Implementar consultas com referências.

### Fase 3 — Motor de regras e fichas

- Desenvolver motor de regras.
- Implementar criação de personagens.
- Implementar progressão.
- Implementar equipamentos e magias.

### Fase 4 — Bestiário e combate

- Estruturar criaturas.
- Implementar bestiário.
- Implementar construtor de encontros.
- Implementar gerenciador de combate.

### Fase 5 — Ferramentas do mestre

- Campanhas.
- Aventuras.
- Sessões.
- PNJs.
- Tesouros.
- Itens mágicos.
- Armadilhas.
- Bastiões.

### Fase 6 — Inteligência artificial

- Integração com Ollama.
- Sistema RAG.
- Consultor de regras.
- Assistente narrativo.
- Assistente de criação.
- Assistente de combate.

### Fase 7 — Finalização

- Testes completos.
- Otimização.
- Revisão da interface.
- Sistema de backup.
- Instalador para Windows.
- Documentação de utilização.

## 26. Instruções para a IA desenvolvedora

Antes de implementar qualquer funcionalidade:

1. Analise os arquivos existentes.
2. Consulte a documentação do projeto.
3. Verifique as regras nos livros correspondentes.
4. Planeje a implementação.
5. Identifique dependências.
6. Implemente em pequenas etapas.
7. Execute testes.
8. Corrija os erros encontrados.
9. Atualize a documentação.
10. Registre o progresso.

Não reescreva arquivos inteiros quando alterações pontuais forem suficientes.

Não implemente funcionalidades duplicadas.

Não adicione dependências desnecessárias.

Não utilize dados fictícios como se fossem dados oficiais.

Não declare uma funcionalidade concluída sem verificar seu funcionamento.

Mantenha o arquivo `PROGRESS.md` atualizado com:

- Funcionalidades concluídas.
- Funcionalidades em desenvolvimento.
- Próximas tarefas.
- Problemas conhecidos.
- Dependências.
- Decisões técnicas.

Mantenha o `CLAUDE.md` conciso, utilizando os documentos da pasta `docs/` para instruções extensas.

## 27. Critérios de sucesso

O projeto será considerado funcional quando permitir:

- Criar personagens válidos segundo as regras revisadas.
- Gerenciar campanhas e sessões.
- Consultar informações dos três livros com referências.
- Criar encontros utilizando criaturas disponíveis.
- Gerenciar combates.
- Automatizar cálculos confiáveis.
- Gerenciar magias, equipamentos e itens mágicos.
- Criar PNJs e aventuras.
- Gerenciar bastiões.
- Utilizar uma IA local como assistente.
- Salvar e restaurar informações.
- Funcionar sem conexão obrigatória com a internet.

## 28. Primeira tarefa

Não comece desenvolvendo todas as funcionalidades simultaneamente.

Comece pela Fase 0.

Inspecione os três livros, determine a cobertura real dos arquivos, identifique problemas de extração e desenvolva o planejamento técnico.

Em seguida, produza:

- ARCHITECTURE.md
- ROADMAP.md
- DATABASE.md
- SOURCE_COVERAGE.md
- DECISIONS.md
- PROGRESS.md
- CLAUDE.md

Apresente o planejamento antes de iniciar a implementação das funcionalidades principais.
