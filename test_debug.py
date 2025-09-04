import pydevd_pycharm

def main():
    print("Hello world-1")
    pydevd_pycharm.settrace('localhost', port=49822, stdoutToServer=True, stderrToServer=True)
    print("Hello world-2")
if __name__ == "__main__":
    main()

