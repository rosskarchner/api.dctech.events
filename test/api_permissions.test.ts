import * as cdk from 'aws-cdk-lib';
import { Template } from 'aws-cdk-lib/assertions';
import { ApiDctechEventsStack } from '../lib/api.dctech.events-stack';

describe('API Permissions', () => {
  let template: Template;

  beforeAll(() => {
    const app = new cdk.App();
    const stack = new ApiDctechEventsStack(app, 'TestStack');
    template = Template.fromStack(stack);
  });

  test('GET routes should NOT have an authorizer', () => {
    const allRoutes = template.findResources('AWS::ApiGatewayV2::Route');
    let getCount = 0;
    for (const [id, route] of Object.entries(allRoutes)) {
      const routeKey = route.Properties.RouteKey;
      if (routeKey.startsWith('GET ')) {
        // GET routes should not have AuthorizationType: "JWT"
        // In CloudFormation, if authorizer is NONE, it often doesn't show up or is "NONE"
        expect(route.Properties.AuthorizationType).toBe('NONE');
        getCount++;
      }
    }
    expect(getCount).toBe(13);
  });

  test('POST, PUT, DELETE routes SHOULD have an authorizer', () => {
    const allRoutes = template.findResources('AWS::ApiGatewayV2::Route');
    let protectedCount = 0;
    for (const [id, route] of Object.entries(allRoutes)) {
      const routeKey = route.Properties.RouteKey;
      if (routeKey.startsWith('POST ') || routeKey.startsWith('PUT ') || routeKey.startsWith('DELETE ')) {
        // Non-GET routes should have AuthorizationType: "JWT"
        expect(route.Properties.AuthorizationType).toBe('JWT');
        protectedCount++;
      }
    }
    // We expect 12 protected routes based on our count
    expect(protectedCount).toBe(12);
  });
});
