import sys, platform

def run(operation, data, lower=True):
    return sys.version.split()[0] + ' ' + platform.python_implementation()
