# Sys Dashboard

![Sys Dashboard](assets/screenshot.png)

Dashboard GTK4 de monitoramento do sistema em tempo real, desenvolvido para Ubuntu com suporte a MacBook (via `applesmc`).

## Funcionalidades

- **Temperatura** — gauges circulares para CPU Core 0, Core 1 e GPU com código de cor dinâmico
- **Cooler** — RPM atual com barra de progresso no range min/max (applesmc)
- **CPU** — uso total e por core + frequência atual
- **Memória** — RAM e swap usados/total
- **Disco** — uso da partição raiz
- **Bateria** — percentual, tensão, corrente, temperatura e status de carregamento
- **Notificação de temperatura** — alerta crítico no desktop quando CPU ou GPU ultrapassar 80°C
- Atualização automática a cada **2 segundos**
- Tema claro/escuro alternável

## Requisitos

- Python 3.10+
- GTK4 + libadwaita
- `lm-sensors` instalado e configurado
- `psutil`

```bash
sudo apt install lm-sensors python3-gi gir1.2-gtk-4.0 gir1.2-adw-1
pip install psutil
sudo sensors-detect
```

## Uso

```bash
git clone https://github.com/TraydeTech/sys-dashboard
cd sys-dashboard
python3 main.py
```

## Compatibilidade

Testado em:
- Ubuntu 26.04 LTS
- MacBook 6,1 (Intel Core 2 Duo) com driver `applesmc` e `nouveau`

## Licença

MIT
