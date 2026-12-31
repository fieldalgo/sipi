# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Child process of sipi.ibis_ami_run: call one model's AMI_Init and AMI_Close.

Run as ``python -I _ami_child.py <job folder>`` by sipi.ibis_ami_run only.
It uses the standard library and ctypes, loads the library named in
job.json, calls AMI_Init on the matrix in input.bin, writes init.json and
output.bin, then calls AMI_Close and writes close.json. Strings the model
returns are read with strnlen up to the job's limit, before AMI_Close frees
them. The parent reports a crash whenever the exit status is not 0, also
after close.json was written (for example a crash while the library is
unloaded at exit), and whenever init.json or close.json is missing.
"""
import array
import ctypes
import json
import os
import sys


def _strnlen():
    if sys.platform == 'win32':
        function = ctypes.cdll.msvcrt.strnlen
    else:
        function = ctypes.CDLL(None).strnlen
    function.argtypes = [ctypes.c_void_p, ctypes.c_size_t]
    function.restype = ctypes.c_size_t
    return function


def _text(pointer, limit, strnlen):
    """(text, too_large) of a NUL-terminated string the model returned."""
    if not pointer:
        return None, False
    length = strnlen(pointer, limit + 1)
    if length > limit:
        return None, True
    return ctypes.string_at(pointer, length).decode('latin-1'), False


def _write(folder, name, data):
    path = os.path.join(folder, name)
    with open(path + '.part', 'w', encoding='utf-8') as handle:
        json.dump(data, handle)
    os.replace(path + '.part', path)


def main(folder):
    with open(os.path.join(folder, 'job.json'), encoding='utf-8') as handle:
        job = json.load(handle)
    rows, columns, limit = job['rows'], job['columns'], job['max_text_bytes']
    samples = array.array('d')
    with open(os.path.join(folder, 'input.bin'), 'rb') as handle:
        samples.fromfile(handle, rows * columns)
    library_path = job['library']
    try:
        if sys.platform == 'win32':
            os.add_dll_directory(os.path.dirname(library_path))
        library = ctypes.CDLL(library_path)
        init, close = library.AMI_Init, library.AMI_Close
    except (OSError, AttributeError) as error:
        _write(folder, 'init.json', dict(status='load_failed', error=str(error)))
        return 0
    text_pointer = ctypes.POINTER(ctypes.c_void_p)
    init.argtypes = [ctypes.POINTER(ctypes.c_double), ctypes.c_long, ctypes.c_long, ctypes.c_double,
                     ctypes.c_double, ctypes.c_char_p, text_pointer, ctypes.POINTER(ctypes.c_void_p), text_pointer]
    init.restype = ctypes.c_long
    close.argtypes = [ctypes.c_void_p]
    close.restype = ctypes.c_long
    strnlen = _strnlen()
    matrix = (ctypes.c_double * (rows * columns)).from_buffer(samples)
    parameters_out, message, handle_out = ctypes.c_void_p(None), ctypes.c_void_p(None), ctypes.c_void_p(None)
    returned = init(matrix, rows, columns - 1, job['sample_interval'], job['symbol_time'],
                    job['parameters_in'].encode('ascii'), ctypes.byref(parameters_out), ctypes.byref(handle_out),
                    ctypes.byref(message))
    out_text, out_large = _text(parameters_out.value, limit, strnlen)
    msg_text, msg_large = _text(message.value, limit, strnlen)
    with open(os.path.join(folder, 'output.bin'), 'wb') as handle:
        samples.tofile(handle)
    _write(folder, 'init.json', dict(status='init_returned', returned=int(returned), parameters_out=out_text,
                                     message=msg_text, too_large=[name for name, large in
                                                                  (('AMI_parameters_out', out_large),
                                                                   ('msg', msg_large)) if large]))
    closed = close(handle_out.value)
    _write(folder, 'close.json', dict(returned=int(closed)))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1]))
