# モデレーションコマンドの有効/無効をここで切り替えられます。
# True = 有効, False = 無効。保存後、Botを再起動すると反映されます。
#
# 特定のサーバーだけ個別に変えたい場合は、Discord上で
# /commandtoggle コマンドを使ってください(そちらの設定が優先されます)。

COMMAND_ENABLED = {
    "purge": False,
    "warn": False,
    "warnings": False,
    "unwarn": False,
    "clearwarnings": False,
    "timeout": False,
    "untimeout": False,
    "slowmode": False,
}
