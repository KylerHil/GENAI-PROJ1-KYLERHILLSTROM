
        method = self._redirect_method(request, response)
        if method is None:
            return None
        return self._redirect_response(request, response)
