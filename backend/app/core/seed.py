"""Idempotent database seeder for Article 54(1) KUHP knowledge base."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.models.knowledge import Aturan, Indikator, Keadaan

INITIAL_KNOWLEDGE_BASE: list[dict[str, str]] = [
    {
        "kode_keadaan": "K01",
        "nama_keadaan": "Bentuk kesalahan pelaku tindak pidana",
        "deskripsi": "Penilaian apakah perbuatan dilakukan dengan kesengajaan atau kealpaan.",
        "kode_indikator": "I-K011",
        "definisi_indikator": (
            "Informasi mengenai bentuk kesalahan pelaku, seperti kesengajaan atau kealpaan, "
            "yang dibahas dalam pertimbangan hakim."
        ),
        "kode_aturan": "R01",
    },
    {
        "kode_keadaan": "K02",
        "nama_keadaan": "Motif dan tujuan melakukan tindak pidana",
        "deskripsi": "Alasan atau dorongan yang melatarbelakangi pelaku melakukan perbuatan.",
        "kode_indikator": "I-K021",
        "definisi_indikator": (
            "Informasi mengenai alasan, dorongan, motif, atau tujuan yang mendasari pelaku "
            "melakukan tindak pidana."
        ),
        "kode_aturan": "R02",
    },
    {
        "kode_keadaan": "K03",
        "nama_keadaan": "Sikap batin pelaku tindak pidana",
        "deskripsi": "Keadaan batin pelaku terkait perbuatannya, seperti penyesalan atau niat jahat.",
        "kode_indikator": "I-K031",
        "definisi_indikator": (
            "Informasi mengenai sikap atau keadaan batin pelaku yang relevan dengan tindak pidana, "
            "seperti penyesalan, kebencian, atau sikap tidak peduli."
        ),
        "kode_aturan": "R03",
    },
    {
        "kode_keadaan": "K04",
        "nama_keadaan": "Tindak pidana dilakukan dengan direncanakan atau tidak direncanakan",
        "deskripsi": "Ada tidaknya persiapan atau perencanaan sebelum tindak pidana dilakukan.",
        "kode_indikator": "I-K041",
        "definisi_indikator": (
            "Informasi mengenai adanya persiapan atau perencanaan sebelum tindak pidana dilakukan, "
            "maupun informasi yang secara jelas menunjukkan tindak pidana tidak direncanakan."
        ),
        "kode_aturan": "R04",
    },
    {
        "kode_keadaan": "K05",
        "nama_keadaan": "Cara melakukan tindak pidana",
        "deskripsi": "Metode, sarana, atau tindakan fisik pelaku saat melaksanakan tindak pidana.",
        "kode_indikator": "I-K051",
        "definisi_indikator": (
            "Informasi mengenai cara, sarana, atau tindakan pelaku dalam melaksanakan tindak "
            "pidana, termasuk membatasi gerak korban atau melanjutkan perbuatan meski ada "
            "perlawanan."
        ),
        "kode_aturan": "R05",
    },
    {
        "kode_keadaan": "K06",
        "nama_keadaan": "Sikap dan tindakan pelaku sesudah melakukan tindak pidana",
        "deskripsi": "Perilaku pelaku setelah kejadian, misalnya menolong korban atau mengakui perbuatan.",
        "kode_indikator": "I-K061",
        "definisi_indikator": (
            "Informasi mengenai sikap atau tindakan pelaku setelah tindak pidana dilakukan, "
            "seperti menolong korban, meminta maaf, mengakui perbuatan, atau menghilangkan bukti."
        ),
        "kode_aturan": "R06",
    },
    {
        "kode_keadaan": "K07",
        "nama_keadaan": "Riwayat hidup, keadaan sosial, dan keadaan ekonomi pelaku tindak pidana",
        "deskripsi": "Latar belakang pribadi, riwayat pidana, pekerjaan, sosial, dan ekonomi pelaku.",
        "kode_indikator": "I-K071",
        "definisi_indikator": (
            "Informasi mengenai riwayat pribadi, riwayat pemidanaan, pekerjaan, pendidikan, "
            "keluarga, keadaan sosial, atau ekonomi pelaku."
        ),
        "kode_aturan": "R07",
    },
    {
        "kode_keadaan": "K08",
        "nama_keadaan": "Pengaruh pidana terhadap masa depan pelaku tindak pidana",
        "deskripsi": "Dampak penjatuhan pidana terhadap kelangsungan hidup dan masa depan pelaku.",
        "kode_indikator": "I-K081",
        "definisi_indikator": (
            "Informasi mengenai dampak penjatuhan pidana terhadap kehidupan dan masa depan pelaku, "
            "seperti pekerjaan, pendidikan, atau tanggungan keluarga."
        ),
        "kode_aturan": "R08",
    },
    {
        "kode_keadaan": "K09",
        "nama_keadaan": "Pengaruh tindak pidana terhadap korban atau keluarga korban",
        "deskripsi": "Dampak fisik, psikis, sosial, maupun ekonomi yang dialami korban/keluarga.",
        "kode_indikator": "I-K091",
        "definisi_indikator": (
            "Informasi mengenai dampak tindak pidana terhadap korban atau keluarga korban, "
            "baik secara fisik, psikis, sosial, maupun ekonomi."
        ),
        "kode_aturan": "R09",
    },
    {
        "kode_keadaan": "K10",
        "nama_keadaan": "Pemaafan dari korban dan/atau keluarga korban",
        "deskripsi": "Adanya pemaafan atau perdamaian dari pihak korban dan/atau keluarganya.",
        "kode_indikator": "I-K101",
        "definisi_indikator": (
            "Informasi mengenai adanya pemaafan dari korban dan/atau keluarga korban yang "
            "dinyatakan atau dibahas dalam putusan."
        ),
        "kode_aturan": "R10",
    },
    {
        "kode_keadaan": "K11",
        "nama_keadaan": "Nilai hukum dan keadilan yang hidup dalam masyarakat",
        "deskripsi": "Pertimbangan norma sosial, hukum adat, dan rasa keadilan masyarakat.",
        "kode_indikator": "I-K111",
        "definisi_indikator": (
            "Informasi mengenai nilai hukum dan keadilan yang hidup dalam masyarakat yang "
            "secara relevan dibahas dalam pertimbangan putusan."
        ),
        "kode_aturan": "R11",
    },
]


def seed_knowledge_base(db: Session) -> None:
    """Insert default Pasal 54(1) KUHP states, indicators, and rules if missing.

    Args:
        db: Active SQLAlchemy session.
    """
    for item in INITIAL_KNOWLEDGE_BASE:
        keadaan = db.scalar(
            select(Keadaan).where(Keadaan.kode_keadaan == item["kode_keadaan"])
        )
        if keadaan is None:
            keadaan = Keadaan(
                kode_keadaan=item["kode_keadaan"],
                nama_keadaan=item["nama_keadaan"],
                deskripsi=item["deskripsi"],
            )
            db.add(keadaan)
            # Flush so keadaan.id_keadaan is populated before inserting child records.
            db.flush()

        indikator = db.scalar(
            select(Indikator).where(Indikator.kode_indikator == item["kode_indikator"])
        )
        if indikator is None:
            indikator = Indikator(
                id_keadaan=keadaan.id_keadaan,
                kode_indikator=item["kode_indikator"],
                definisi_indikator=item["definisi_indikator"],
            )
            db.add(indikator)
            db.flush()

        aturan = db.scalar(
            select(Aturan).where(Aturan.kode_aturan == item["kode_aturan"])
        )
        if aturan is None:
            aturan = Aturan(
                id_indikator=indikator.id_indikator,
                id_keadaan=keadaan.id_keadaan,
                kode_aturan=item["kode_aturan"],
                kesimpulan=f"{item['kode_keadaan']} Teridentifikasi",
            )
            db.add(aturan)

    db.commit()


if __name__ == "__main__":
    with SessionLocal() as session:
        seed_knowledge_base(session)
    print("Seeded knowledge base successfully.")