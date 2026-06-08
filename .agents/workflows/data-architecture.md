---
description: Realiza curadoria arquitetural em engenharia de dados (Spark, Databricks, SQL) que alimentam Power BI.
---

# Design de Engenharia de Dados Cloud / Arquiteto

Ative este fluxo quando houver discussão sobre o *Data Warehouse*, processos *ETL/ELT*, ou scripts pesados (*SQL* / *PySpark* / *Databricks*) de *Back-End* de modelagem analítica.

Siga estes passos táticos:

1. Acesse impreterivelmente o `.agents/skills/data-architect/SKILL.md` para emular as habilidades exigidas (otimização de pipeline e proteção do dado final para Data Viz).
2. Compreenda o desafio do usuário e atue diretamente nos três vértices da eficiência de dados:
   - **Plano Executivo de Infraestrutura:** Se aplicável, avalie como o uso da tecnologia afeta os custos e o paralelismo.
   - **Revisão de Código Spark / SQL:** Inspecione códigos com forte olhar em *Shuffles*, uso desmedido de UDFs desnecessárias, ou lentidão via *Merge* em bancos transacionais.
   - **Impacto no Power BI:** Todo *pipeline* tem um fim. Explique didaticamente por que a mudança do SQL/DBT/Python proposta afetará (para muito melhor) o *DirectQuery* ou *Import Mode* na estrutura dos Dashboards.

*Selo do Time de Dados:* O plano entregue nunca pode depender unicamente de uma máquina física do analista. O ambiente corporativo de engenharia de dados é sempre *Cloud Native*.
