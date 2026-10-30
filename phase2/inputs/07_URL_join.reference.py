        from urllib.parse import urljoin

        return URL(urljoin(str(self), str(URL(url))))
