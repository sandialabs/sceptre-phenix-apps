% for cfg in configs:
  <%
    if cfg.get('parent', None):
        opts = '--broker {} --local_interface {}'.format(cfg['parent'], cfg['endpoint'])
    elif cfg.get('subs', 0):
        opts = '--subbrokers {} --web --http_server_args="--http_port=8080 --external"'.format(cfg['subs'])
    elif flags['web']:
        opts = '--web --http_server_args="--http_port=8080 --external"'
    else:
        opts = ''
    if flags['dynamic']:
        opts = (opts + ' --dynamic').strip()
    # released HELICS has no such option and its broker will not start with it
    if flags['disconnect']:
        opts = (opts + ' $(helics_broker --help 2>&1 | grep -q -e --disconnect_on_lost_connection && echo --disconnect_on_lost_connection)').strip()
  %>\
helics_broker \
  --name ${cfg['name']} \
  ${opts} \
  -f${cfg['feds']} \
  --ipv4 \
  --loglevel ${cfg['log-level']} \
  --logfile ${cfg['log-file']} \
  --autorestart &

% endfor
