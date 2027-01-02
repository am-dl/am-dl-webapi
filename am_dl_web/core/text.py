def clean(value):
    try:
        value.encode('utf-8')
        return value
    except UnicodeEncodeError:
        return value.encode('utf-16-le', 'surrogatepass').decode('utf-16-le', 'replace')
