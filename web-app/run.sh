#!/bin/bash

if [ "$1" = "--separate-cda-terminal" ]
then
    separate_cda_terminal="konsole --noclose --new-tab -e"
    separate_cda_command="python console-display-app/manage_console_display.py . --web" 
elif [ ! -z "$1" ]
then
    echo Unexpected parameters [$*]
    exit 1
fi

exit_wait_sleep_length=5

# We are now using Lua 5.4.
# Depending on whether we are in the Balena or
# Linux development context, the path executable
# may be different
if [ ! -z "$(which lua5.4)" ]
then
    LUA54=lua5.4
else
    LUA54=lua
fi

# We pass $start_dir to the lua process and it
# does an lfs.chdir() to that directory
# after all of the local lua files are loaded.
# The reason we need to do this is related to the
# way the app runs in the development environment -
# the CWD at start time is a symlink, we need to
# chdir to the symlink target so that relative
# links in the Lua work as they need to.
if [ -z $RUN_DIR ]
then
    # When running on RPi, up-to-date copies of
    # sh/lua scripts, jar and web
    # resources are all copied from /home/maneline
    # into the run directory /var/run/maneline.
    cd /var/run/maneline
    for d in lua web_ui console_display-app jar run.sh
    do
        rm -rf ./$d
        cp -R /home/maneline/$d .
    done
else
    # When running on Linux/macOS development environment
    # the run directory is supplied in the environment
    # variable $RUN_DIR and the copying has been done
    # before the current script starts
    cd $RUN_DIR
fi

start_dir=$(pwd)
echo Starting Pegasus and maneline CLI in directory $start_dir

export cli_jar=$(ls -1 jar/*.jar | sort -r | head -1)
echo cli jar path=$(pwd)/$cli_jar

if [ "$(whoami)" = "root" ]
then
  # Using root credentials as an indicator that we are on RPi
  # TODO: something more intentional  
  python console-display-app/manage_console_display.py . --fb-both &
  cda_pid=$!
  echo Console display being managed by process $cda_pid
elif [ ! -z "$separate_cda_command" ]
then
  nohup $separate_cda_terminal $separate_cda_command & 
  cda_pid=$!
  echo Console display in separate window being managed by process $cda_pid
  echo Press ENTER to continue, ctrl-C to abort
  read -e -t5
else
  python console-display-app/manage_console_display.py . --web &
  cda_pid=$!
  echo Console display being managed by process $cda_pid
fi

sleep 5

cd ./lua

while true
do
    # Under Lua 5.1 the :close() method on a file descriptor opened
    # with io:popen() returns a boolean (always true?) and there is
    # no way of accessing the true exit status of the subprocess.
    # TODO: Now we are using Lua 5.4 we should see whether we need this.
    exit_status_file=$start_dir/cli_exit_status
    if [ -f $exit_status_file ]
    then
        rm $exit_status_file
    fi

    # The lua process started on the next line will be the
    # parent process for the Java CLI session
    $LUA54 ./run.lua "$start_dir" | tee $start_dir/run.lua.log 2>&1
    cli_exit_status=$?

    if [ -f $exit_status_file ]
    then
        cli_exit_status=$(cat $exit_status_file)
        rm $exit_status_file
    fi
    echo "Pegasus/CLI app has exited with status $cli_exit_status"

    if [ "$cli_exit_status" = "101" ]
    then
        echo Restart of CLI process due to user request
        rm amp-details.json
        rm preset-details.json
    else
        break
    fi
done

sync ; sync

if [ ! -z $cda_pid ]
then
  kill $cda_pid
fi

# Allow the background sleep/curl subprocess to return its status
wait

sync ; sync

echo "The Pegasus/CLI container will exit in $exit_wait_sleep_length seconds"
sleep $exit_wait_sleep_length

echo "Pegasus/CLI container will exit now"
exit $cli_run_status