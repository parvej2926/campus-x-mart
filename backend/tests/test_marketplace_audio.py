from unittest.mock import Mock


def test_listing_audio_upload_is_saved_and_returned_in_products(client, make_user, make_item, monkeypatch):
    import cloudinary.uploader

    seller = make_user(verified=True)
    item = make_item(seller=seller)["item"]
    monkeypatch.setattr("main.settings.APP_ENV", "prod")
    monkeypatch.setattr("main.settings.CLOUDINARY_CLOUD_NAME", "test-cloud")
    monkeypatch.setattr("main.settings.CLOUDINARY_UPLOAD_PRESET", "test-preset")
    upload = Mock(return_value={
        "secure_url": "https://res.cloudinary.com/test-cloud/video/upload/campus-audio.mp3",
        "public_id": "campus-x-mart/listings/1/campus-audio",
    })
    monkeypatch.setattr(cloudinary.uploader, "unsigned_upload", upload)

    response = client.post(
        f"/api/listings/{item['item_id']}/media",
        headers=seller["headers"],
        files={"file": ("sample.mp3", b"ID3\x04\x00\x00sample-audio", "audio/mpeg")},
    )

    assert response.status_code == 201, response.text
    assert response.json()["media"]["media_type"] == "AUDIO"
    upload.assert_called_once()
    assert upload.call_args.args[1] == "test-preset"
    assert upload.call_args.kwargs["resource_type"] == "video"

    listings = client.get("/api/listings/mine", headers=seller["headers"])
    assert listings.status_code == 200, listings.text
    assert listings.json()["items"][0]["uploaded_audio_url"] == response.json()["media"]["media_url"]

    products = client.get("/api/items", headers=seller["headers"])
    assert products.status_code == 200, products.text
    assert products.json()["items"][0]["uploaded_audio_url"] == response.json()["media"]["media_url"]


def test_listing_audio_upload_rejects_mime_type_with_invalid_signature(client, make_user, make_item):
    seller = make_user(verified=True)
    item = make_item(seller=seller)["item"]

    response = client.post(
        f"/api/listings/{item['item_id']}/media",
        headers=seller["headers"],
        files={"file": ("not-audio.mp3", b"not an audio file", "audio/mpeg")},
    )

    assert response.status_code == 415
