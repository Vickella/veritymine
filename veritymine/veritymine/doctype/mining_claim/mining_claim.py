from frappe.model.document import Document
from veritymine.utils.security import validate_mine_hierarchy


class MiningClaim(Document):
    def validate(self):
        validate_mine_hierarchy(company=self.company, mine=self.mine)
