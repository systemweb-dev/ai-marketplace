class Notifier:
    def send(self, to, body):
        raise NotImplementedError


class EmailNotifier(Notifier):
    def send(self, to, body):
        return {"channel": "email", "to": to, "body": body}


class SmsNotifier(Notifier):
    def send(self, to, body):
        return {"channel": "sms", "to": to, "body": body}


def notify(order_id, channel):
    notifier = EmailNotifier() if channel == "email" else SmsNotifier()
    return notifier.send(order_id, "pedido %s" % order_id)
