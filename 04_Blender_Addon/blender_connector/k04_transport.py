"""Distinct K04 route and response protocol. No legacy downgrade."""
from .write_transport import CandidateTransport, response
from .write_http import dispatch


class K04Transport(CandidateTransport):
    def _dispatch(self, raw):
        return dispatch(raw, self.endpoint, self.token, self.host, "/v4/write/")

    def _response(self, status, data):
        return response(status, data, "bc-write-v4")
