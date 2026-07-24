import config


def send_email(ses, subject, text, html):
    ses.send_email(
        Source=config.SENDER,
        Destination={"ToAddresses": [config.RECIPIENT]},
        Message={
            "Subject": {"Data": subject, "Charset": "UTF-8"},
            "Body": {
                "Text": {"Data": text, "Charset": "UTF-8"},
                "Html": {"Data": html, "Charset": "UTF-8"},
            },
        },
    )
