import time
from urllib.parse import unquote

from jeepney import DBusAddress, MessageType, new_method_call
from jeepney.io.blocking import open_dbus_connection


class CaptureError(Exception):
    pass


def _wait_response(conn, handle, timeout):
    match = ("type='signal',interface='org.freedesktop.portal.Request',"
             "member='Response',path='%s'" % handle)
    dbus = DBusAddress('/org/freedesktop/DBus', bus_name='org.freedesktop.DBus',
                       interface='org.freedesktop.DBus')
    conn.send_and_get_reply(new_method_call(dbus, 'AddMatch', signature='s',
                                            body=(match,)), timeout=5)
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        ev = conn.receive(timeout=max(deadline - time.monotonic(), 0.1))
        if ev is None:
            continue
        if (ev.header.message_type == MessageType.signal
                and ev.header.fields.get(3) == 'Response'):
            return ev.body[0], ev.body[1]
    raise CaptureError('portal de screenshot nao respondeu a tempo')


def capture(interactive=False):
    conn = open_dbus_connection(bus='SESSION')
    try:
        portal = DBusAddress('/org/freedesktop/portal/desktop',
                             bus_name='org.freedesktop.portal.Desktop',
                             interface='org.freedesktop.portal.Screenshot')
        msg = new_method_call(portal, 'Screenshot', signature='sa{sv}',
                              body=('', {'interactive': ('b', interactive)}))
        reply = conn.send_and_get_reply(msg, timeout=5)
        code, payload = _wait_response(conn, reply.body[0],
                                       timeout=120.0 if interactive else 10.0)
        if code != 0:
            return None
        uri = payload['uri'][1]
        if not uri.startswith('file://'):
            raise CaptureError('URI inesperada retornada pelo portal: %r' % uri)
        return unquote(uri[len('file://'):])
    finally:
        conn.close()
