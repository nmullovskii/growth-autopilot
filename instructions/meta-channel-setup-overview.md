# Meta Channel Setup Overview

This is the trimmed Meta setup now used by the platform for Marketing API launches.

## Officially required to launch and manage campaigns by API

- Backend `META_APP_ID`
- Backend `META_APP_SECRET`
- OAuth access token with `ads_management` and `ads_read`
- Meta ad account ID
- Facebook Page ID for the ad creative

## Required by the campaign creation flow

- Campaign: `name`, `objective`, `status`, `special_ad_categories`
- Ad set: `name`, `campaign_id`, `daily_budget`, `billing_event`, `optimization_goal`, `targeting`
- Creative: `name`, `object_story_spec.page_id`, `object_story_spec.link_data.link`, ad text, CTA, and image asset
- Ad: `name`, `adset_id`, `creative`, `status`

## Optional but important

- `pixel_id`: needed for stronger website conversion optimization flows
- `instagram_actor_id`: needed for some Instagram-first creative setups

## Removed as unnecessary from setup

- `business_id`
- Manual `billing_configured`
- Manual `ad_account_active`
- Manual `app_id_present`
- Manual `app_secret_present`
- Manual `system_user_token_present`
- Manual billing issue and funds-estimate fields

## Source links

- https://developers.facebook.com/docs/marketing-api/reference/ad-campaign-group
- https://developers.facebook.com/docs/marketing-api/get-started
- https://developers.facebook.com/docs/permissions/
