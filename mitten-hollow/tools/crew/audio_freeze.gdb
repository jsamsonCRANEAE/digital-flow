set pagination off
set confirm off
set non-stop on
handle SIGPIPE nostop noprint
python
import gdb, time
class Pause(gdb.Breakpoint): # where the sound thread of Godot 4.6.3 (Linux editor) has picked up a sound's notes and is about to read them
    n = 0
    def stop(self):
        Pause.n += 1
        if Pause.n % 40 == 0: time.sleep(0.03)      # only this thread waits, the game goes on
        return False
Pause("*0x3a25754")
end
run
python print("PAUSED %d times in %d copies" % (Pause.n // 40, Pause.n))
bt 6
